"""Native explicit S3 input structure and separately executable interpretation promises."""
from importlib.resources import files
import json

from .behavior import Obligation,obligation_map

STRUCTURE=json.loads(files(__package__).joinpath("schemas/s3-configuration.schema.json").read_text(encoding="utf-8"))
FORMAT_POLICY="annotation"
OBLIGATIONS=obligation_map(
    Obligation("storage.s3-configuration","Explicit S3 client input values",
        ("The caller supplies a mapping of literal configuration values.",),
        "Validate the declared required keys and field choices before constructing the client. Apply each declared "
        "optional default without mutating the mapping; only the declared enabled string produces a true capability. "
        "Unrelated keys are ignored. Do not consult the process environment, discover credentials or probe storage. "
        "Declared write-only credentials are omitted from the configuration representation and all validation errors.",
        (("enabled_value","on"),)),
    Obligation("storage.s3-endpoint","S3 destination, bucket and region",
        ("Constructing an S3 client configuration.",),
        "Require the declared scheme and an explicit valid hostname or IPv6 address, without user information, "
        "whitespace, backslashes, percent escapes, a non-root path, nonempty query or fragment. An explicit port must be "
        "in the declared range. Virtual addressing rejects IP literals. Bucket and region must match their declared "
        "patterns; bucket names also reject consecutive dots.",
        (("scheme","https"),("allowed_paths",("","/")),("port_range",(1,65535)),
         ("bucket_pattern",r"[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]"),("region_pattern",r"[a-z0-9-]+"))),
    Obligation("storage.s3-capability-dependency","Explicit Object Lock capability",
        ("Constructing an S3 client with the dependent capability enabled.",),
        "Reject the configuration unless its declared required capability is also enabled.",
        (("dependent_attribute","object_lock"),("required_attribute","versioning"))),
)
