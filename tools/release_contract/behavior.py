"""Read scoped native promises; source/test bindings and executions stay separate."""
from guavajam.contracts.behavior import PROFILE, Obligation
from .cli import literal, validate_literal

PROJECTION_PROFILE = "guavajam.behavior.normative.v1"
from a_guavajam_native_contract_gfm_renderer.common import canonical, digest


def read_obligations(obligations):
    if type(obligations) is not dict or not obligations or len(obligations) > 10_000:
        raise ValueError("behavior readout requires a bounded native obligation map")
    records = {}
    for identity, item in sorted(obligations.items()):
        if not isinstance(item, Obligation) or identity != item.identifier:
            raise ValueError("native obligation identity differs from its owner")
        records[identity] = {"subject":item.subject, "conditions":list(item.conditions),
            "outcome":item.outcome, "parameters":{key:literal(value) for key,value in item.parameters}}
    return {"profile":PROFILE, "obligations":records}


def reader_facts(record):
    if (type(record) is not dict or record.keys() != {"profile", "obligations"}
            or record["profile"] != PROFILE):
        raise ValueError("unsupported native behavior readout")
    if type(record["obligations"]) is not dict or not record["obligations"] or len(record["obligations"]) > 10_000:
        raise ValueError("invalid native obligation collection")
    for identity, item in sorted(record["obligations"].items()):
        if type(item) is not dict or item.keys() != {"subject", "conditions", "outcome", "parameters"}:
            raise ValueError("behavior bindings cannot replace normative promises")
        if type(item["conditions"]) is not list or type(item["parameters"]) is not dict:
            raise ValueError("invalid native obligation frame")
        Obligation(identity,item["subject"],tuple(item["conditions"]),item["outcome"],tuple(item["parameters"].items()))
        for value in item["parameters"].values():
            validate_literal(value)
        for key in ("subject", "conditions", "outcome"):
            yield ("behavior", identity, key), item[key]
        for key,value in sorted(item["parameters"].items()):
            yield ("behavior", identity, "parameter", key), value


def normative(record):
    list(reader_facts(record))
    return {"projection":PROJECTION_PROFILE,"native":record}


def normative_digest(record):
    return digest(canonical(normative(record)))


def compare(previous, current):
    left, right = dict(reader_facts(previous)), dict(reader_facts(current))
    before, after = normative_digest(previous), normative_digest(current)
    changes = [{"coordinate":list(key), "before":left.get(key), "after":right.get(key),
                "status":"review-required"}
               for key in sorted(left.keys() | right.keys()) if left.get(key) != right.get(key)]
    return {"status":"review-required" if changes else "unchanged",
            "before":before, "after":after, "changes":changes}


def reader_subjects(record):
    return {coordinate:("obligation",coordinate[1]) for coordinate,_ in reader_facts(record)}
