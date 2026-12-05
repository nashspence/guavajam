"""Directional comparisons require explicit review bound to exact native identities."""
from guavajam.contracts.encoding import canonical,digest
from . import package

PROFILE="guavajam.contract-decisions.v1"


def reason(value):
    if type(value) is not str or not value.strip() or len(value.encode("utf-8"))>32768:
        raise ValueError("an explicit bounded compatibility decision is required")
    return value


def initial(contract,*,scope,rationale):
    """An initial contract is an explicit decision, never a missing-baseline fallback."""
    return {"kind":"initial-contract","contract":package.digests(contract,scope=scope),
            "rationale":reason(rationale)}


def comparison(previous,current,*,scope,direction):
    result=package.compare(previous,current,scope=scope,direction=direction)
    required={}
    for change in result["changes"]:
        if change["comparison"]["status"] not in {"breaking","review-required"}:
            continue
        identities=[item["coordinate"] for item in change["comparison"].get("changes",[]) if "coordinate" in item]
        if not identities:
            identities=[change["subject"]]
        entry={"component":change["component"],"kind":change["kind"],"subject":change["subject"],
               "identities":identities,"status":change["comparison"]["status"]}
        key=digest(canonical({"before":result["before"],"after":result["after"],"change":change}))
        required[key]=entry
    return {"profile":PROFILE,"comparison":result,"required":required}


def review(previous,current,*,scope,direction,decisions):
    plan=comparison(previous,current,scope=scope,direction=direction)
    if (type(plan) is not dict or plan.keys()!={"profile","comparison","required"} or plan["profile"]!=PROFILE
            or type(decisions) is not dict or decisions.keys()!=plan["required"].keys()):
        raise ValueError("compatibility review has missing, stale or unowned decisions")
    result=plan["comparison"]
    before,after=result["before"]["normative"],result["after"]["normative"]
    reviewed={}
    for key,item in sorted(decisions.items()):
        if (type(item) is not dict or item.keys()!={"before","after","identities","rationale"}
                or item["before"]!=before or item["after"]!=after
                or item["identities"]!=plan["required"][key]["identities"]):
            raise ValueError("compatibility decision differs from the exact old/new facts")
        reason(item["rationale"])
        reviewed[key]=item
    return {"profile":PROFILE,"comparison_sha256":digest(canonical(result)),
            "before":result["before"],"after":result["after"],"decisions":reviewed}
