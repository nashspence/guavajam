"""Current source-asset identity and validation promises, separate from storage custody."""
from .behavior import Obligation, obligation_map

OBLIGATIONS = obligation_map(
    Obligation('asset.origin', 'Committed approved asset origin',
        ('Reading content/asset-policy.json or constructing its approved source origin.',),
        'A source without remote assets may omit the policy. An existing policy must have a canonical '
        'non-symlink path and decode to an object containing only the declared field. Require a literal '
        'lowercase HTTPS DNS origin under the declared host pattern: no user information, port, path, '
        'query, fragment, IP address or normalization. This source declaration supplies neither '
        'credentials nor storage/release authority.',
        (('fields', ('origin',)),
         ('host_pattern', r'(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}\Z'))),
    Obligation('asset.locator', 'Content-addressed source asset locator',
        ('Parsing a source asset reference against its approved origin.',),
        'Match the entire unnormalized destination exactly against the approved origin, declared path '
        'prefix, lowercase 64-character hexadecimal SHA-256 digest and one declared extension. Reject '
        'extra URL components, alternate origins, case changes, escapes and ambiguous paths. A locator '
        'names a byte identity; parsing it does not prove delivery, retention or matching bytes. Inline '
        'images additionally require an extension in the image MIME declaration; other media have '
        'their own validation boundary.',
        (('path_prefix', '/sha256/'),
         ('extensions', ('png','jpg','jpeg','webp','svg','bin','mp3','mp4','vtt')))),
    Obligation('asset.source-budgets', 'Non-media source asset accounting',
        ('Verifying the work source asset references.',),
        'Bound the union of image/download reference targets in each checked source document. Across '
        'the work, bound distinct counted non-media targets and the sum of their unique target byte '
        'sizes as declared; repeated uses of the same target do not multiply its budget. Native '
        'audio/video/caption validation and its byte budgets remain separate.',
        (('maximum_references',128), ('maximum_total_bytes',100*1024*1024))),
    Obligation('asset.bytes', 'Individual image and opaque asset bytes',
        ('Checking bytes used as an ordinary image or opaque download.',),
        'Reject bytes above the declared individual bound. Images must be nonempty; opaque downloads '
        'may be empty. Verify each delivered image/download SHA-256 against its source locator, and '
        'reject invalid, mismatched or oversized content rather than substituting another representation. '
        'A matching digest is not authorization to publish otherwise prohibited content.',
        (('maximum_bytes',10*1024*1024),)),
    Obligation('asset.image-types', 'Validated image types and raster bounds',
        ('Validating an image response or preparing image bytes.',),
        'The extension and response MIME type must agree with the declared image mapping; ignore MIME '
        'parameters and compare its normalized media type. Decode raster content using the corresponding '
        'declared format, verify its structure and load its pixels. Require at most the declared pixel '
        'count and exactly the declared frame count; reject decompression-bomb warnings/errors and '
        'invalid raster data. SVG follows its separate passive profile.',
        (('mime_types',(('png','image/png'),('jpg','image/jpeg'),('jpeg','image/jpeg'),
                        ('webp','image/webp'),('svg','image/svg+xml'))),
         ('raster_formats',(('png','PNG'),('jpg','JPEG'),('jpeg','JPEG'),('webp','WEBP'))),
         ('maximum_pixels',40_000_000), ('frames',1))),
    Obligation('asset.passive-svg', 'Passive source SVG profile',
        ('Interpreting an asset declared as SVG.',),
        'Require UTF-8 XML with the declared SVG namespace and svg root. Reject DTD/entity declarations '
        'and non-XML processing instructions. Permit only the declared element names. Reject event '
        'attributes, declared active/reference attribute names, undeclared namespaced attributes, '
        'CSS URL/import/expression syntax and backslash escapes in attribute values; permit only the '
        'declared XML namespace attributes. This is a passive asset profile, not arbitrary SVG support.',
        (('namespace','{http://www.w3.org/2000/svg}'),
         ('elements',('svg','g','defs','title','desc','path','rect','circle','ellipse','line','polyline',
                      'polygon','text','tspan','textPath','clipPath','mask','marker','pattern',
                      'linearGradient','radialGradient','stop')),
         ('forbidden_attributes',('style','href','src','base')),
         ('xml_attributes',('{http://www.w3.org/XML/1998/namespace}space',
                            '{http://www.w3.org/XML/1998/namespace}lang')))),
    Obligation('asset.opaque-download', 'Opaque asset delivery and private capture exclusion',
        ('Validating a bin asset and its anonymous delivery headers.',),
        'Treat bin bytes as the declared opaque MIME type, never executable inline presentation. '
        'Reject native conversation JSON and archive inputs recognized by the separate source-custody '
        'boundary regardless of their filename. Public delivery must declare the opaque MIME type, '
        'attachment disposition and nosniff content-type option.',
        (('mime_type','application/octet-stream'),('disposition','attachment'),('content_type_options','nosniff'))),
    Obligation('asset.delivery', 'Bounded ordinary asset delivery',
        ('Fetching an ordinary image or opaque asset through the public HTTPS source verifier.',),
        'Use an unauthenticated canonical-host HTTPS request with DNS-pinned, TLS-verified transport '
        'and the declared deadline. DNS destinations must be public or separately authorized by the '
        'operator network policy; the publisher source policy cannot grant that authority. Require '
        'the declared success status without following redirects. Request and accept only the declared '
        'content encoding. Read chunks within the declared bound, reject oversized or malformed '
        'Content-Length and require any declared length to match the completed response. Errors and '
        'timeouts close the connection. Media range/transport and storage credentials are separate.',
        (('timeout_seconds',30),('success_status',200),('content_encoding','identity'),('maximum_chunk_bytes',65536))),
)
