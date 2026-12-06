"""One bounded native payload; provenance and executed evidence belong outside it."""
import json
import re

from a_guavajam_native_contract_gfm_renderer.common import (
    INPUT_SCHEMA, ENCODING, MAX_INPUT_BYTES, canonical, digest, exact_fields)
from guavajam.contracts.encoding import decode as decode_json
from . import native
from .scope import Scope

SCHEMA = "guavajam.contract-package.v1"
SCOPE = "selected-native-subjects"
MAX_RECORDS = 4096


class PackageError(ValueError):
    pass


def _copy(value):
    return json.loads(canonical(value))


def _identity(contract):
    kind, _ = native.reader(contract)
    if kind == "cli":
        return kind, tuple(contract["command"])
    if kind == "json-schema":
        return kind, (contract["root"],)
    if kind == "behavior":
        return kind, ()
    raise PackageError("unsupported native subject identity")


def _owners(scope):
    if not isinstance(scope, Scope):
        raise PackageError("native package requires independently accounted component owners")
    owners = {component.name:component for component in scope.components}
    if not owners or len(owners) != len(scope.components):
        raise PackageError("ambiguous component ownership")
    return owners


def prepare(envelopes, *, scope):
    """Compile selected native subjects; this never asserts full release closure."""
    owners = _owners(scope)
    if type(envelopes) is not list or not envelopes or len(envelopes) > MAX_RECORDS:
        raise PackageError("native package requires a bounded nonempty selection")
    try:
        if len(canonical(envelopes)) > MAX_INPUT_BYTES:
            raise PackageError("native inputs exceed the package byte profile")
        components, promises = {}, {}
        for envelope in envelopes:
            exact_fields(envelope, {"schema","component","version","contract"})
            if envelope["schema"] != INPUT_SCHEMA or envelope["component"] not in owners:
                raise PackageError("native input has an unsupported envelope or unowned component")
            version = envelope["version"]
            if type(version) is not str or re.fullmatch(r"(?:0|[1-9][0-9]*)[.](?:0|[1-9][0-9]*)[.](?:0|[1-9][0-9]*)",version) is None:
                raise PackageError("unsupported component version")
            component = components.setdefault(envelope["component"],{"version":version,"native":[]})
            if component["version"] != version:
                raise PackageError("one component cannot mix native versions")
            contract = _copy(envelope["contract"])
            kind, reader = native.reader(contract)
            facts = list(reader.reader_facts(contract))
            if not facts:
                raise PackageError("native subject has no independently enumerated facts")
            for coordinate,_ in facts:
                owner = envelope["component"],tuple(coordinate)
                if owner in promises:
                    raise PackageError("multiple inputs claim one native fact")
                promises[owner] = True
            # Source-file grouping is audit information. Merge disjoint native
            # obligations into one component record without duplicating promises.
            if kind == "behavior":
                existing = next((item for item in component["native"] if item["profile"] == contract["profile"]),None)
                if existing is not None:
                    existing["obligations"].update(contract["obligations"])
                    continue
            identity = _identity(contract)
            if any(_identity(item) == identity for item in component["native"]):
                raise PackageError("duplicate native subject identity")
            component["native"].append(contract)
        for component in components.values():
            for contract in component["native"]:
                list(native.reader(contract)[1].reader_facts(contract))
            component["native"].sort(key=_identity)
        for component in components.values():
            obligations={identity for item in component["native"] if item["profile"]=="guavajam.behavior.v1"
                         for identity in item["obligations"]}
            adapters={}
            def check_adapters(contract):
                for parameter in contract["parameters"]:
                    value=parameter["converter"]
                    if value["kind"]!="adapter":continue
                    if value["obligation"] not in obligations:
                        raise PackageError("native converter has no owning behavioral obligation")
                    previous=adapters.setdefault(value["identity"],value)
                    if previous!=value:raise PackageError("native converter identity has conflicting semantics")
                for child in contract["subcommands"]:check_adapters(child["parser"])
            for contract in component["native"]:
                if contract["profile"]=="guavajam.argparse.v1":check_adapters(contract)
        projections = {contract["profile"]:native.reader(contract)[1].PROJECTION_PROFILE
                       for component in components.values() for contract in component["native"]}
        value = {"schema":SCHEMA,"encoding":ENCODING,"qualification_scope":SCOPE,
                 "projection_profiles":projections,"components":components}
        if len(canonical(value)) > MAX_INPUT_BYTES:
            raise PackageError("native package exceeds its finite byte profile")
        return _copy(value)
    except PackageError:
        raise
    except (ValueError,TypeError,KeyError,AttributeError,UnicodeError,RecursionError) as exc:
        raise PackageError("unsupported or invalid native package input") from exc


def validate(value, *, scope):
    try:
        exact_fields(value,{"schema","encoding","qualification_scope","projection_profiles","components"})
        if (value["schema"] != SCHEMA or value["encoding"] != ENCODING
                or value["qualification_scope"] != SCOPE or type(value["components"]) is not dict):
            raise PackageError("unsupported native package profile or accounting scope")
        envelopes = []
        for component,record in value["components"].items():
            exact_fields(record,{"version","native"})
            if type(record["native"]) is not list:
                raise PackageError("native component records require an ordered list")
            envelopes.extend({"schema":INPUT_SCHEMA,"component":component,"version":record["version"],"contract":contract}
                             for contract in record["native"])
        expected = prepare(envelopes,scope=scope)
        if canonical(value) != canonical(expected):
            raise PackageError("native package is stale or not in its canonical typed form")
        return value
    except PackageError:
        raise
    except (ValueError,TypeError,KeyError,AttributeError,UnicodeError,RecursionError) as exc:
        raise PackageError("unsupported or invalid native package") from exc


def decode(raw, *, scope):
    try:
        value=decode_json(raw,maximum=MAX_INPUT_BYTES)
        return validate(value,scope=scope)
    except (ValueError,TypeError,UnicodeError,RecursionError) as exc:
        raise PackageError("invalid native package bytes") from exc


def render_inputs(value, *, scope):
    """Derive inert renderer requests without storing a duplicate native tree."""
    validate(value,scope=scope)
    for name,component in sorted(value["components"].items()):
        for contract in component["native"]:
            yield _copy({"schema":INPUT_SCHEMA,"component":name,"version":component["version"],"contract":contract})


def join(observations, *, scope, components):
    """Compose separately observed owners without importing their implementations."""
    owners=_owners(scope)
    if (type(components) is not set or not components or not components<=owners.keys()
            or any(owners[name].kind!="python" for name in components)
            or type(observations) is not dict or observations.keys()!=components):
        raise PackageError("native composition requires every independently selected component")
    envelopes=[]
    for name,values in sorted(observations.items()):
        if (type(values) is not list or not values
                or any(type(value) is not dict or value.get("component")!=name for value in values)):
            raise PackageError("native observations contain missing or misowned inputs")
        envelopes.extend(values)
    result=prepare(envelopes,scope=scope)
    if result["components"].keys()!=components:
        raise PackageError("native composition omitted an observed component")
    return result


def normative(value, *, scope):
    validate(value,scope=scope)
    # Compute this projection from the one native payload; do not retain a
    # second expanded normative/fact tree in the package or publication.
    return {key:value[key] for key in ("schema","encoding","qualification_scope","projection_profiles")} | {
        "components":{name:{"version":component["version"],"native":[
            native.reader(contract)[1].normative(contract) for contract in component["native"]]}
            for name,component in sorted(value["components"].items())}}


def digests(value, *, scope):
    return {"native_payload":digest(canonical(validate(value,scope=scope))),
            "normative":digest(canonical(normative(value,scope=scope)))}


def compare(previous, current, *, scope, previous_usage, current_usage):
    """Compare semantics across versions; retain applicability as separate review events."""
    from . import usage
    before, after = digests(previous, scope=scope), digests(current, scope=scope)
    try:
        old_usage, new_usage = usage.select(previous, previous_usage), usage.select(current, current_usage)
    except ValueError as exc:
        raise PackageError('invalid per-subject schema usage') from exc

    def subjects(value):
        return {(name, *_identity(contract)): contract
                for name, record in value['components'].items() for contract in record['native']}

    def status(changes):
        values = {change['comparison']['status'] for change in changes}
        return next((name for name in ('review-required', 'breaking', 'compatible') if name in values), 'unchanged')

    def event(component, kind, subject, left, right, coordinate):
        return {'component': component, 'kind': kind, 'subject': subject, 'comparison': {
            'status': 'review-required', 'reason': 'release applicability changed',
            'changes': [{'coordinate': coordinate, 'before': left, 'after': right}]}}

    applicability = []
    for name in sorted(previous['components'].keys() | current['components'].keys()):
        left = previous['components'].get(name, {}).get('version')
        right = current['components'].get(name, {}).get('version')
        if left != right:
            applicability.append(event(name, 'component-version', [], left, right, [name, 'version']))
    for name, root in sorted(old_usage.keys() | new_usage.keys()):
        left, right = list(old_usage.get((name, root), ())), list(new_usage.get((name, root), ()))
        if left != right:
            applicability.append(event(name, 'schema-usage', [root], left, right, [name, 'json-schema', root, 'usage']))

    old, new = subjects(previous), subjects(current)
    changes = []
    for identity in sorted(old.keys() | new.keys()):
        name, kind, subject = identity
        if identity not in old or identity not in new:
            changes.append({'component': name, 'kind': kind, 'subject': list(subject),
                            'comparison': {'status': 'review-required', 'reason': 'native subject added or removed'}})
            continue
        left, right = old[identity], new[identity]
        _, reader = native.reader(left)
        directions = (sorted(set(old_usage[name, subject[0]]) | set(new_usage[name, subject[0]]))
                      if kind == 'json-schema' else [None])
        for direction in directions:
            result = (reader.compare(left, right, direction=direction) if kind == 'json-schema'
                      else reader.compare(left, right))
            if result['status'] == 'unchanged':
                if canonical(reader.normative(left)) == canonical(reader.normative(right)):
                    continue
                result = {'status': 'review-required', 'reason': 'unclassified native projection change'}
                if direction is not None:
                    result['direction'] = direction
            changes.append({'component': name, 'kind': kind, 'subject': list(subject), 'comparison': result})
    return {'status': status(changes + applicability), 'semantic_status': status(changes),
            'schema_usage': {'before': _copy(previous_usage), 'after': _copy(current_usage)},
            'before': before, 'after': after, 'changes': changes, 'applicability': applicability}
