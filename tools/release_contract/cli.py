"""Finite inert argparse readouts from native grammar owners; no documentation rendering."""
import argparse
from dataclasses import dataclass
import math
from pathlib import Path

PROFILE = "guavajam.argparse.v1"
PROJECTION_PROFILE = "guavajam.argparse.normative.v1"


class CliProfileError(ValueError):
    pass


@dataclass(frozen=True)
class ConverterAdapter:
    identity: str
    description: str
    obligation: str

    def record(self):
        if any(not isinstance(v, str) or not v.strip() for v in
               (self.identity, self.description, self.obligation)):
            raise CliProfileError("custom converter requires semantics and a conformance obligation")
        return {"kind": "adapter", "identity": self.identity,
                "description": self.description, "obligation": self.obligation}


def literal(value):
    if value is argparse.SUPPRESS:
        return {"kind": "suppressed"}
    if value is None:
        return {"kind": "null"}
    if type(value) in {str, bool, int}:
        return {"kind": {str: "text", bool: "boolean", int: "integer"}[type(value)], "value": value}
    if type(value) is float and math.isfinite(value):
        return {"kind": "float", "hex": value.hex()}
    if isinstance(value, Path):
        return {"kind": "path", "value": str(value)}
    if type(value) in {tuple, list}:
        return {"kind": "tuple" if type(value) is tuple else "list",
                "items": [literal(item) for item in value]}
    if type(value) is dict and all(type(key) is str for key in value):
        return {"kind": "mapping", "items": {key: literal(value[key]) for key in sorted(value)}}
    raise CliProfileError("unsupported argparse literal")


ACTIONS = {
    argparse._StoreAction: "store",
    argparse._StoreConstAction: "store-constant",
    argparse._StoreTrueAction: "store-true",
    argparse._StoreFalseAction: "store-false",
    argparse._AppendAction: "append",
    argparse._AppendConstAction: "append-constant",
    argparse._CountAction: "count",
    argparse._ExtendAction: "extend",
    argparse._HelpAction: "help",
    argparse._VersionAction: "version",
}
CONVERTERS = {str: "text", int: "integer", float: "float", Path: "path"}


def supplied(owner):
    value = getattr(owner, "_guavajam_declared_fields", None)
    if not isinstance(value, frozenset):
        raise CliProfileError("argparse construction must use the native declaration boundary")
    return value


def conversion(action, adapters):
    if action.type is None:
        return {"kind": "none" if "type" in supplied(action) else "implicit"}
    for converter, identity in CONVERTERS.items():
        if action.type is converter:
            return {"kind": "builtin", "identity": identity}
    try:
        adapter = adapters.get(action.type)
    except TypeError:
        adapter = None
    if adapter is not None:
        return adapter.record()
    raise CliProfileError("unsupported argparse converter; declare and qualify an adapter")


def choices(action):
    if action.choices is None:
        return {"kind": "none" if "choices" in supplied(action) else "absent"}
    if type(action.choices) not in {list, tuple, dict}:
        raise CliProfileError("unsupported argparse choices container")
    if len(action.choices) > 4096:
        raise CliProfileError("argparse choices exceed the supported profile")
    return {"kind": "restricted", "values": [literal(v) for v in action.choices]}


def arity(value):
    if value is None:
        return {"kind": "single"}
    if type(value) is int and value >= 0:
        return {"kind": "fixed", "count": value}
    if value in {"?": "optional", "*": "zero-or-more", "+": "one-or-more",
                 argparse.REMAINDER: "remainder", argparse.PARSER: "parser"}:
        return {"kind": {"?": "optional", "*": "zero-or-more", "+": "one-or-more",
                         argparse.REMAINDER: "remainder", argparse.PARSER: "parser"}[value]}
    raise CliProfileError("unsupported argparse arity")


def parameter_identity(action):
    names = action.option_strings
    # Declaration order selects the primary spelling; an alphabetically earlier
    # alias must not replace the owner's existing semantic identity.
    return next((name for name in names if name.startswith("--")),names[0]) if names else action.dest


def parameter(action, adapters):
    if type(action) not in ACTIONS:
        raise CliProfileError("unsupported argparse action")
    supplied(action)
    if not isinstance(action.dest, str):
        raise CliProfileError("unsupported argparse destination")
    result = {
        "identity": parameter_identity(action),
        "names": list(action.option_strings) or [action.dest],
        "destination": action.dest,
        "required": action.required,
        "action": ACTIONS[type(action)],
        "arity": arity(action.nargs),
        "converter": conversion(action, adapters),
        "default": {"declared": "default" in supplied(action), "value": literal(action.default)},
        "constant": {"declared": "const" in supplied(action), "value": literal(action.const)},
        "choices": choices(action),
        "metavar": {"declared": "metavar" in supplied(action), "value": literal(action.metavar)},
        "help": literal(action.help),
    }
    if isinstance(action, argparse._VersionAction):
        result["version"] = literal(action.version)
    return result


def read_parser(parser, command, *, adapters=None):
    adapters = {} if adapters is None else adapters
    supplied(parser)
    if (parser.prefix_chars != "-" or parser.fromfile_prefix_chars is not None
            or parser.conflict_handler != "error" or parser.formatter_class is not argparse.HelpFormatter
            or any(group not in (parser._positionals, parser._optionals) for group in parser._action_groups)):
        raise CliProfileError("unsupported argparse parser settings")
    if (not isinstance(command, (list, tuple)) or not command
            or any(not isinstance(part, str) or not part for part in command)):
        raise CliProfileError("native command identity is required")
    parameters, subcommands, selectors, positional_order = [], [], [], []
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            positional_order.append({"kind":"subcommand"})
            supplied(action)
            if type(action) is not argparse._SubParsersAction:
                raise CliProfileError("unsupported argparse subcommand action")
            seen = set()
            for name, child in action.choices.items():
                if id(child) in seen:
                    continue
                seen.add(id(child))
                aliases = sorted(key for key, value in action.choices.items() if value is child and key != name)
                subcommands.append({"name": name, "aliases": aliases,
                                    "parser": read_parser(child, [*command, name], adapters=adapters)})
            selectors.append({"destination": action.dest, "required": action.required,
                              "arity": arity(action.nargs), "help": literal(action.help),
                              "metavar": literal(action.metavar)})
        else:
            parameters.append(parameter(action, adapters))
            if not action.option_strings:
                positional_order.append({"kind":"parameter","identity":parameter_identity(action)})
    identities = [p["identity"] for p in parameters]
    if len(set(identities)) != len(identities) or len(selectors) > 1:
        raise CliProfileError("ambiguous native CLI identity")
    groups = []
    for group in parser._mutually_exclusive_groups:
        supplied(group)
        members = sorted(parameter_identity(a) for a in group._group_actions)
        if not members or any(member not in identities for member in members):
            raise CliProfileError("unsupported argparse group membership")
        groups.append({"required": group.required, "members": members})
    if len({tuple(group["members"]) for group in groups}) != len(groups):
        raise CliProfileError("ambiguous native CLI group identity")
    return {
        "profile": PROFILE, "command": list(command),
        "description": literal(parser.description), "context": literal(parser.epilog),
        "usage": literal(parser.usage),
        "settings": {"allow_abbrev": parser.allow_abbrev, "exit_on_error": parser.exit_on_error,
                     "prefix_chars": parser.prefix_chars, "argument_default": literal(parser.argument_default),
                     "namespace_defaults": literal(parser._defaults)},
        "parameters": sorted(parameters, key=lambda p: p["identity"]),
        "groups": sorted(groups, key=lambda g: g["members"]),
        "subcommand_selection": selectors[0] if selectors else None,
        "positional_order":positional_order,
        "subcommands": sorted(subcommands, key=lambda c: c["name"]),
    }


def _exact(value, keys):
    if type(value) is not dict or value.keys() != keys:
        raise CliProfileError("unsupported native CLI fields or missing fields")


def validate_literal(value, depth=0):
    """Check the inert Python-value codec without invoking a renderer."""
    if depth > 64 or type(value) is not dict:
        raise CliProfileError("unsupported native literal")
    kind = value.get("kind")
    if type(kind) is not str:
        raise CliProfileError("unsupported native literal kind")
    if kind in {"null", "suppressed"}:
        _exact(value, {"kind"})
    elif kind in {"text", "path", "boolean", "integer"}:
        _exact(value, {"kind", "value"})
        if type(value["value"]) is not {"text":str, "path":str, "boolean":bool, "integer":int}[kind]:
            raise CliProfileError("invalid typed native literal")
    elif kind == "float":
        _exact(value, {"kind", "hex"})
        try:
            number = float.fromhex(value["hex"])
        except (ValueError, TypeError) as exc:
            raise CliProfileError("invalid native float") from exc
        if not math.isfinite(number) or number.hex() != value["hex"]:
            raise CliProfileError("noncanonical native float")
    elif kind in {"list", "tuple", "mapping"}:
        _exact(value, {"kind", "items"})
        expected = dict if kind == "mapping" else list
        if type(value["items"]) is not expected:
            raise CliProfileError("invalid native container")
        if kind == "mapping" and any(type(key) is not str for key in value["items"]):
            raise CliProfileError("native mapping requires text keys")
        for item in value["items"].values() if kind == "mapping" else value["items"]:
            validate_literal(item, depth + 1)
    else:
        raise CliProfileError("unsupported native literal")


def _arity(value):
    if type(value) is not dict:
        raise CliProfileError("invalid native arity")
    if value.get("kind") == "fixed":
        _exact(value, {"kind", "count"})
        if type(value["count"]) is not int or value["count"] < 0:
            raise CliProfileError("invalid native fixed arity")
    else:
        _exact(value, {"kind"})
        if value["kind"] not in {"single", "optional", "zero-or-more", "one-or-more", "remainder", "parser"}:
            raise CliProfileError("unsupported native arity")


def _validate(record):
    _exact(record, {"profile", "command", "description", "context", "usage", "settings", "parameters",
                    "groups", "subcommand_selection", "positional_order", "subcommands"})
    if (record["profile"] != PROFILE or type(record["command"]) is not list or not record["command"]
            or len(record["command"]) > 16
            or any(type(part) is not str or not part or len(part) > 256 for part in record["command"])):
        raise CliProfileError("unsupported native command identity")
    for key in ("description", "context", "usage"):
        validate_literal(record[key])
        if record[key]["kind"] not in {"null", "text", "suppressed"}:
            raise CliProfileError("unsupported native help text")
    settings = record["settings"]
    _exact(settings, {"allow_abbrev", "exit_on_error", "prefix_chars", "argument_default", "namespace_defaults"})
    if (any(type(settings[key]) is not bool for key in ("allow_abbrev", "exit_on_error"))
            or settings["prefix_chars"] != "-"):
        raise CliProfileError("unsupported native parser settings")
    for key in ("argument_default", "namespace_defaults"):
        validate_literal(settings[key])
    if settings["namespace_defaults"]["kind"] != "mapping":
        raise CliProfileError("native namespace defaults require a mapping")
    if any(type(record[key]) is not list for key in ("parameters", "groups", "subcommands", "positional_order")):
        raise CliProfileError("unsupported native CLI collections")
    identities, positionals = set(), set()
    for item in record["parameters"]:
        keys = {"identity", "names", "destination", "required", "action", "arity", "converter", "default",
                "constant", "choices", "metavar", "help"}
        if type(item) is dict and item.get("action") == "version":
            keys.add("version")
        _exact(item, keys)
        names = item["names"]
        if (type(names) is not list or not names or any(type(n) is not str or not n for n in names)
                or len(set(names)) != len(names) or type(item["identity"]) is not str
                or item["identity"] not in names or item["identity"] in identities
                or type(item["destination"]) is not str or type(item["required"]) is not bool
                or item["action"] not in ACTIONS.values()):
            raise CliProfileError("invalid native parameter identity or action")
        identities.add(item["identity"])
        if not names[0].startswith("-"):
            if names != [item["destination"]]:
                raise CliProfileError("invalid native positional identity")
            positionals.add(item["identity"])
        elif any(not name.startswith("-") for name in names):
            raise CliProfileError("invalid native option spellings")
        _arity(item["arity"])
        converter = item["converter"]
        if type(converter) is not dict:
            raise CliProfileError("invalid native converter")
        if converter.get("kind") in {"none", "implicit"}:
            _exact(converter, {"kind"})
        elif converter.get("kind") == "builtin":
            _exact(converter, {"kind", "identity"})
            if converter["identity"] not in CONVERTERS.values():
                raise CliProfileError("unsupported native converter")
        elif converter.get("kind") == "adapter":
            _exact(converter, {"kind", "identity", "description", "obligation"})
            ConverterAdapter(converter["identity"], converter["description"], converter["obligation"]).record()
        else:
            raise CliProfileError("unsupported native converter")
        for key in ("default", "constant", "metavar"):
            _exact(item[key], {"declared", "value"})
            if type(item[key]["declared"]) is not bool:
                raise CliProfileError("invalid native declared presence")
            validate_literal(item[key]["value"])
        validate_literal(item["help"])
        if item["help"]["kind"] not in {"null", "text", "suppressed"}:
            raise CliProfileError("unsupported native help text")
        if "version" in item:
            validate_literal(item["version"])
        choice = item["choices"]
        if type(choice) is not dict:
            raise CliProfileError("invalid native choices")
        if choice.get("kind") == "restricted":
            _exact(choice, {"kind", "values"})
            if type(choice["values"]) is not list or len(choice["values"]) > 4096:
                raise CliProfileError("unsupported native choices")
            for value in choice["values"]:
                validate_literal(value)
        elif choice.get("kind") in {"none", "absent"}:
            _exact(choice, {"kind"})
        else:
            raise CliProfileError("unsupported native choices")
    groups = set()
    for group in record["groups"]:
        _exact(group, {"members", "required"})
        members = group["members"]
        if (type(members) is not list or not members or any(type(m) is not str for m in members)
                or len(set(members)) != len(members) or not set(members) <= identities
                or tuple(sorted(members)) in groups or type(group["required"]) is not bool):
            raise CliProfileError("invalid native argument alternatives")
        groups.add(tuple(sorted(members)))
    selector = record["subcommand_selection"]
    if selector is not None:
        _exact(selector, {"destination", "required", "arity", "help", "metavar"})
        if type(selector["destination"]) is not str or type(selector["required"]) is not bool:
            raise CliProfileError("invalid native subcommand selector")
        _arity(selector["arity"])
        validate_literal(selector["help"])
        validate_literal(selector["metavar"])
    actual, selectors = [], 0
    for slot in record["positional_order"]:
        if type(slot) is not dict:
            raise CliProfileError("invalid native positional slot")
        if slot.get("kind") == "parameter":
            _exact(slot, {"kind", "identity"})
            if type(slot["identity"]) is not str:
                raise CliProfileError("invalid native positional slot identity")
            actual.append(slot["identity"])
        elif slot.get("kind") == "subcommand":
            _exact(slot, {"kind"})
            selectors += 1
        else:
            raise CliProfileError("unsupported native positional slot")
    if len(actual) != len(set(actual)) or set(actual) != positionals or selectors != (selector is not None):
        raise CliProfileError("native positional order must own each slot exactly once")
    names = set()
    for child in record["subcommands"]:
        _exact(child, {"name", "aliases", "parser"})
        aliases = child["aliases"]
        if (type(child["name"]) is not str or not child["name"] or type(aliases) is not list
                or any(type(alias) is not str or not alias for alias in aliases)
                or len({child["name"], *aliases}) != len(aliases) + 1
                or names & {child["name"], *aliases}
                or type(child["parser"]) is not dict
                or child["parser"].get("command") != [*record["command"], child["name"]]):
            raise CliProfileError("invalid native subcommand identity")
        names.update({child["name"], *aliases})
    if record["subcommands"] and selector is None:
        raise CliProfileError("native subcommands lack a selector")


def _reader_facts(record):
    """Enumerate native readout fields before any renderer selects its passages."""
    _validate(record)
    command = tuple(record["command"])
    for key in ("description", "context", "usage", "subcommand_selection", "positional_order"):
        yield (*command, "command", key), record[key], (*command, "command")
    for key, value in record["settings"].items():
        yield (*command, "setting", key), value, (*command, "command")
    for item in record["parameters"]:
        for key, value in item.items():
            if key != "identity":
                yield (*command, "parameter", item["identity"], key), value, (*command, "parameter", item["identity"])
    for group in record["groups"]:
        # Membership, rather than group number/title/source position, identifies this relationship.
        coordinate = (*command, "alternatives", *sorted(group["members"]))
        yield (*coordinate, "members"), group["members"], coordinate
        yield (*coordinate, "required"), group["required"], coordinate
    for child in record["subcommands"]:
        yield (*command, "subcommand", child["name"], "aliases"), child["aliases"], (*command, "command")
        yield from _reader_facts(child["parser"])


def reader_facts(record):
    for coordinate, value, _ in _reader_facts(record):
        yield coordinate, value


def reader_subjects(record):
    return {coordinate:subject for coordinate, _, subject in _reader_facts(record)}


def reader_contexts(record):
    """Finite reading context from native commands, independent of GFM generation."""
    _validate(record)
    result={}
    def add(subject,heading,titles,relations):
        if (subject,"heading") in result:raise CliProfileError("ambiguous reading context identity")
        result[subject,"heading"]={"kind":"heading","level":2,"text":heading,"titles":titles}
        if relations:result[subject,"navigation"]={"kind":"navigation","targets":relations}
    def visit(value,parent=None):
        command=tuple(value["command"]);name=" ".join(command);owner=(*command,"command")
        parameters={item["identity"]:(*command,"parameter",item["identity"]) for item in value["parameters"]}
        alternatives={tuple(sorted(group["members"])):(*command,"alternatives",*sorted(group["members"]))
                      for group in value["groups"]}
        links=[]
        if parent is not None:links.append(((*parent,"command")," ".join(parent)))
        links.extend((parameters[identity],identity) for identity in sorted(parameters))
        links.extend((subject,"Alternatives: "+", ".join(members)) for members,subject in sorted(alternatives.items()))
        links.extend(((*child["parser"]["command"],"command")," ".join(child["parser"]["command"]))
                     for child in sorted(value["subcommands"],key=lambda item:item["name"]))
        add(owner,"Invocation",[name],links)
        for identity,subject in parameters.items():
            related=[(owner,name)]
            related.extend((group,"Alternatives: "+", ".join(members))
                           for members,group in sorted(alternatives.items()) if identity in members)
            add(subject,"Parameter "+identity,[name,name+" — "+identity],related)
        for members,subject in alternatives.items():
            add(subject,"Argument alternatives: "+", ".join(members),[name,name+" — argument alternatives"],
                [(owner,name),*((parameters[identity],identity) for identity in members)])
        for child in value["subcommands"]:visit(child["parser"],command)
    visit(record)
    return result


def normative(record):
    # CLI prose presently includes operating promises, so this conservative
    # profile retains every native field. Source/test bindings are not fields.
    list(reader_facts(record))
    def ordered(value):
        return value | {
            "parameters": sorted(value["parameters"], key=lambda p:p["identity"]),
            "groups": sorted(value["groups"], key=lambda g:sorted(g["members"])),
            "subcommands": [child | {"parser":ordered(child["parser"])}
                            for child in sorted(value["subcommands"], key=lambda c:c["name"])],
        }
    return {"projection":PROJECTION_PROFILE,"native":ordered(record)}


def compare(previous, current):
    from a_guavajam_native_contract_gfm_renderer.common import canonical,digest
    left,right=dict(reader_facts(previous)),dict(reader_facts(current))
    changes=[{"coordinate":list(key),"before":left.get(key),"after":right.get(key),
              "status":"review-required"}
             for key in sorted(left.keys()|right.keys()) if left.get(key)!=right.get(key)]
    before, after = digest(canonical(normative(previous))), digest(canonical(normative(current)))
    if before != after and not changes:
        changes.append({"status":"review-required","reason":"unclassified native projection change"})
    return {"status":"review-required" if changes else "unchanged",
            "before":before,"after":after,"changes":changes}
