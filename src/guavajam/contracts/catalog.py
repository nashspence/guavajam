"""Native catalog structure, resource bounds and observable behavioral promises."""
from importlib.resources import files
import json

from .behavior import Obligation, obligation_map

STRUCTURE = json.loads(files(__package__).joinpath("schemas/catalog.schema.json").read_text(encoding="utf-8"))
FORMAT_POLICY = "annotation"
OBLIGATIONS = obligation_map(
        Obligation("catalog.size", "catalog input and canonical encoding",
            ("Reading a catalog or validating its canonical representation.",),
            "Reject a representation larger than the declared byte bound.",
            (("maximum_bytes", 16 * 1024 * 1024),)),
        Obligation("catalog.message-bytes", "edition commit message",
            ("Validating an edition message.",),
            "Accept text only within the declared UTF-8 byte bound; character count is not a substitute.",
            (("maximum_bytes", 65536),)),
        Obligation("catalog.calendar", "edition publication date",
            ("Validating the published field.",),
            "Require a real Gregorian calendar date in YYYY-MM-DD form."),
        Obligation("catalog.revision-uniqueness", "edition sequence",
            ("Validating all edition records.",),
            "Reject a repeated edition revision; different revisions may reuse a content tree."),
        Obligation("catalog.json-members", "catalog JSON input",
            ("Decoding a catalog object.",),
            "Reject duplicate JSON member names instead of choosing a first or last value."),
        Obligation("catalog.finite-json", "catalog JSON input",
            ("Decoding catalog JSON.",),
            "Reject non-finite numeric tokens."),
        Obligation("catalog.encoding", "canonical catalog bytes",
            ("Encoding a catalog.",),
            "Use UTF-8 JSON with the declared serializer settings and suffix.",
            (("json_options", (("ensure_ascii", False), ("sort_keys", True), ("indent", 2))),
             ("suffix", "\n"))),
        Obligation("catalog.accepted-prefix", "retained accepted editions",
            ("Comparing a previously retained catalog with a candidate catalog.",),
            "Retain the entire previous ordered edition prefix byte-for-value; entries cannot shrink, change or reorder."),
        Obligation("catalog.parsing-authority", "catalog validation",
            ("Parsing or structurally validating a catalog.",),
            "Parsing supplies no signer or publication acceptance authority; discovery verifies identities, order and first-parent continuity independently."),
)
