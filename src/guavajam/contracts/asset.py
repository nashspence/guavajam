"""Native source-asset identity, validation and separate private/public custody promises."""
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
    Obligation('asset.object-identity', 'Opaque storage versions and strong entity tags',
        ('Validating an observed storage identity or deciding whether a version can retain bytes.',),
        'A version is an opaque nonempty UTF-8 string within the declared byte bound and without '
        'declared control characters. Require a strong quoted entity tag matching the declared '
        'grammar; never interpret it as a content digest. Missing versions and the declared '
        'replaceable version spellings do not establish immutability. Compare replaceable '
        'spellings with a missing version for provider readback identity.',
        (('maximum_version_bytes',1024),('forbidden_version_pattern',r'[\x00-\x1f\x7f]'),
         ('etag_pattern',r'"[\x21\x23-\x7e]{1,1024}"'),('replaceable_versions',('null',)))),
    Obligation('asset.pin-record', 'Closed private asset mapping',
        ('Reading, constructing or writing a private digest-to-storage mapping.',),
        'Require exactly the declared fields and schema. Reuse the native asset key prefix, '
        'extensions, MIME declarations and individual recording or ordinary-data byte bounds. '
        'The digest and extension must exactly match the key. The byte count is a nonnegative '
        'integer rather than a boolean; only an opaque bin object may be empty. Validate optional '
        'version and strong entity tag independently. A missing retention time requires a missing '
        'mode; an asserted retention time requires a positive bounded integer, declared mode and '
        'immutable version. Private mappings use the declared sidecar directory and bounded JSON '
        'MIME profile. Require complete bytes matching observed metadata before decoding. Reject '
        'an oversized serialized mapping before writing it.',
        (('schema','guavajam.asset.v1'),
         ('fields',('schema','sha256','extension','version_id','etag','byte_count','content_type','retain_until','retention_mode')),
         ('maximum_record_bytes',8192),('record_mime','application/json'),('directory','.pins/'),
         ('retention_modes',('governance','compliance')),('maximum_retain_until',9007199254740991))),
    Obligation('asset.pin-custody', 'Observed bytes and monotonic private commitments',
        ('Pinning uploaded bytes or updating an existing private mapping.',),
        'Read complete bytes against the observed key, version, strong entity tag, length, MIME '
        'and identity encoding. Hash exact bytes against the source key and validate their native '
        'format before creating a pin. Optional retention must be requested explicitly for a '
        'future bounded time on a store with object locking and an immutable version; verify '
        'storage readback. Never reassign the declared immutable fields or weaken a prior time '
        'or mode. Require mapping storage retention to cover its claimed commitment. Write '
        'conditionally against the observed sidecar, applying retention atomically and using '
        'the declared private cache policy. Read back the exact mapping; identical retries do '
        'not write. A private mapping supplies no public delivery authority.',
        (('immutable_fields',('version_id','etag','sha256','extension','byte_count','content_type')),
         ('cache_control','no-store'))),
    Obligation('asset.release-record', 'Separate public asset authorization record',
        ('Reading or conditionally issuing a public delivery authorization.',),
        'Require exactly the declared fields and schema, a full publication identity, canonical '
        'source origin and validated native private pin. Use the declared release directory '
        'outside the private staging prefix. Reuse the private record byte, MIME and cache '
        'bounds and require complete stored bytes before decoding. Preserve the original '
        'issuing publication, origin and immutable pin fields when a later edition reuses an '
        'object. Only retention extensions may change an existing record; never weaken its '
        'time or mode. Retain the release record at least as long as its pin commitment. '
        'Conditionally write against the observed record, read back the exact value, and avoid '
        'writes for an identical retry. A private object or pin alone cannot grant delivery.',
        (('schema','guavajam.asset-release.v1'),('fields',('schema','publication','origin','asset')),
         ('directory','released/'))),
)
