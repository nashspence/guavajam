"""Assemble and authenticate exact selected-native records with explicit predecessor selection."""
from dataclasses import dataclass

from guavajam.contracts.encoding import PROFILE,canonical,digest
from . import authentication,custody,decisions,package,preparation

SCHEMA="guavajam.contract-release-record.v1"
DIRECTIONS={"accepted-input","emitted-output"}


@dataclass(frozen=True)
class Initial:
    rationale: str


@dataclass(frozen=True)
class Previous:
    sha256: str
    custody: custody.Custody


def validate(value):
    if (type(value) is not dict or value.keys()!={"schema","encoding","qualification_scope",
            "preparation_sha256","publication_sha256","direction","baseline","compatibility"}
            or value["schema"]!=SCHEMA or value["encoding"]!=PROFILE
            or value["qualification_scope"]!=package.SCOPE
            or type(value["direction"]) is not str or value["direction"] not in DIRECTIONS):
        raise ValueError("unsupported release record profile or qualification scope")
    authentication.sha256(value["preparation_sha256"])
    authentication.sha256(value["publication_sha256"])
    review=value["compatibility"]
    if value["baseline"] is None:
        if type(review) is not dict or review.keys()!={"kind","contract","rationale"} or review["kind"]!="initial-contract":
            raise ValueError("initial records require an explicit initial-contract decision")
        decisions.reason(review["rationale"])
        if type(review["contract"]) is not dict or review["contract"].keys()!={"native_payload","normative"}:
            raise ValueError("initial decision has incomplete native identities")
        for identity in review["contract"].values():
            authentication.sha256(identity)
    else:
        authentication.sha256(value["baseline"])
        if (type(review) is not dict or review.keys()!={"profile","comparison_sha256","before","after","decisions"}
                or review["profile"]!=decisions.PROFILE or type(review["decisions"]) is not dict
                or any(type(review[k]) is not dict for k in ("before","after"))):
            raise ValueError("release record lacks exact predecessor compatibility decisions")
        authentication.sha256(review["comparison_sha256"])
        for key,item in review["decisions"].items():
            authentication.sha256(key)
            if (type(item) is not dict or item.keys()!={"before","after","identities","rationale"}
                    or item["before"]!=review["before"].get("normative")
                    or item["after"]!=review["after"].get("normative")
                    or type(item["identities"]) is not list or not item["identities"]
                    or any(type(identity) is not list or any(type(part) is not str for part in identity)
                           for identity in item["identities"])):
                raise ValueError("compatibility decisions have unsupported exact identities")
            decisions.reason(item["rationale"])
        for key in ("before","after"):
            if type(review[key]) is not dict or review[key].keys()!={"native_payload","normative"}:
                raise ValueError("comparison has incomplete native identities")
            for identity in review[key].values():
                authentication.sha256(identity)
    if len(canonical(value))>authentication.MAX_RECORD_BYTES:
        raise ValueError("release record exceeds the finite byte profile")
    return value


def authenticated_inputs(selected,*,expected_sha256,scope,release_signers,principal,publisher_signers):
    """An independently selected accepted record is the historical trust root."""
    release_signers=custody.policy(release_signers,selected)
    authenticated=authentication.verify(selected.root/"RECORD.json",selected.root/"RECORD.json.sig",
        expected_sha256=expected_sha256,allowed_signers=release_signers,principal=principal,
        candidate_root=selected.root,excluded_roots=list(selected.roots()[1:]))
    value=validate(authenticated.value())
    retained=custody.inspect(selected,scope=scope,publisher_signers=publisher_signers)
    retained_identity = retained["preparation"]["contract"]
    decision_identity = value["compatibility"]["contract"] if value["baseline"] is None else value["compatibility"]["after"]
    if decision_identity != retained_identity:
        raise ValueError("authenticated compatibility identities differ from the retained contract")
    if (value["preparation_sha256"]!=digest(canonical(retained["preparation"]))
            or value["publication_sha256"]!=digest(canonical(retained["publication"]))):
        raise ValueError("authenticated record binds different retained release inputs")
    return authenticated,value,retained


def assemble(selected,*,scope,baseline,direction,reviews,release_signers,principal,publisher_signers):
    if type(direction) is not str or direction not in DIRECTIONS:
        raise ValueError("release comparison requires an explicit supported direction")
    current=custody.inspect(selected,scope=scope,publisher_signers=publisher_signers)
    native=current["native"]
    if package.digests(native,scope=scope)!=current["preparation"]["contract"]:
        raise ValueError("current normative projection differs from the prepared contract")
    if type(baseline) is Initial:
        if reviews!={}:
            raise ValueError("initial-contract decisions cannot contain stale predecessor reviews")
        predecessor=None
        decision=decisions.initial(native,scope=scope,rationale=baseline.rationale)
    elif type(baseline) is Previous:
        predecessor=authentication.sha256(baseline.sha256)
        _,_,previous=authenticated_inputs(baseline.custody,expected_sha256=predecessor,scope=scope,
            release_signers=release_signers,principal=principal,publisher_signers=publisher_signers)
        from . import publication
        publication.verify(current["preparation"],selected.repository,current["publication"]["edition"],
            ref=current["publication"]["accepted_tip"],allowed_signers=publisher_signers,
            previous=previous["catalog"])
        if previous["publication"]["edition"]==current["publication"]["edition"]:
            raise ValueError("each candidate requires a fresh exact documentation edition")
        decision=decisions.review(previous["native"],native,scope=scope,direction=direction,decisions=reviews)
        if decision["before"]!=previous["preparation"]["contract"]:
            raise ValueError("historical normative projection requires an explicit supported mapping")
    else:
        raise ValueError("choose an explicit initial decision or exact retained predecessor")
    return validate({"schema":SCHEMA,"encoding":PROFILE,"qualification_scope":package.SCOPE,
        "preparation_sha256":digest(canonical(current["preparation"])),
        "publication_sha256":digest(canonical(current["publication"])),"direction":direction,
        "baseline":predecessor,"compatibility":decision})


def verify(selected,*,expected_sha256,scope,baseline,release_signers,principal,publisher_signers):
    authenticated,value,_=authenticated_inputs(selected,expected_sha256=expected_sha256,scope=scope,
        release_signers=release_signers,principal=principal,publisher_signers=publisher_signers)
    reviews={} if value["baseline"] is None else value["compatibility"]["decisions"]
    expected=assemble(selected,scope=scope,baseline=baseline,direction=value["direction"],reviews=reviews,
                      release_signers=release_signers,principal=principal,publisher_signers=publisher_signers)
    if canonical(value)!=canonical(expected):
        raise ValueError("release record differs from the independently selected baseline and exact decisions")
    return authenticated
