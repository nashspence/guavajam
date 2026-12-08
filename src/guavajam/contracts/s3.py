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
    Obligation('storage.s3-credentials','Operator-selected private S3 credential input',
        ('Loading storage variables before selecting a scoped S3 client operation.',),
        'Copy the explicit caller mapping or, when none is supplied, the process environment. '
        'Read the path selected by the declared environment variable, falling back to the '
        'declared filename beneath the supplied work root. A selected file must exist; an '
        'absent fallback permits explicit environment values. Open without following a final '
        'symlink or blocking on a special file. Require a regular file owned by the current '
        'user with none of the declared mode bits. Bound both observed size and actual read '
        'bytes, then decode using the declared encoding. Interpret blank/comment lines, an '
        'optional literal export prefix and one assignment per line as data. File keys come '
        'only from the shared native S3 schema properties; shell-style quoting and comments '
        'produce one literal value without executing substitutions or expanding variables. '
        'Later assignments override earlier or inherited values. Require nonempty values '
        'for the shared schema required keys and return only declared properties, without '
        'mutating the caller mapping. Do not probe storage, discover another credential '
        'chain or expose supplied values in errors. Client value/type validation and '
        'operation-specific independent credential roles remain separately owned.',
        (('environment_variable','S3_ENV'),('default_filename','.env.assets'),
         ('maximum_file_bytes',16384),('forbidden_mode_bits',0o077),('encoding','utf-8'))),
)
