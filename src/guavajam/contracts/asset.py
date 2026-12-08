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
    Obligation('asset.release-authorization', 'Accepted-edition public asset issuance',
        ('Planning or applying delivery eligibility for an exact selected edition and reviewed remote tip.',),
        'Use the declared operator-remote name grammar and fetch the ordinary publication ref into '
        'the declared local tracking ref. Require the exact reviewed remote tip and independently '
        'verify its complete accepted first-parent history with external publisher trust. The '
        'selected revision must be an accepted edition. Privately prepare its exact source-derived '
        'asset mappings and check every existing release for compatible identity and origin before '
        'public writes. Planning reads privately, leaves applied and public_delivery_verified false, '
        'and issues neither writes nor anonymous-delivery checks. Applying rechecks the exact remote '
        'tip before the first write, issues compatible records and verifies public source delivery '
        'before reporting success. Partial writes and lost success replies are retained; retry '
        'the same accepted edition without creating another publication. Emit only the declared '
        'result fields and schema. Credential construction uses the declared inspection/issuance '
        'operations, independently supplied private-read and release files, matching declared '
        'storage attributes and distinct access-key identities; inherited credentials cannot '
        'replace selected files. Neither a private pin nor a signed side-branch draft can issue.',
        (('schema','guavajam.asset-release-result.v1'),
         ('fields',('schema','revision','publication_tip','assets','applied','public_delivery_verified')),
         ('tracking_ref','refs/guavajam/asset-release/publication'),
         ('remote_name_pattern',r'[A-Za-z0-9][A-Za-z0-9._-]*'),
         ('storage_fields',('endpoint','region','bucket','addressing_style','versioning','object_lock','conditional_writes')),
         ('inspection_operation','inspect'),('issuance_operation','release'))),
    Obligation('asset.private-preparation', 'Private exact-source preparation result',
        ('Qualifying a committed source snapshot before signing or public release is relevant.',),
        'Validate exact committed source and its privately pinned asset bytes, optionally requiring '
        'verified storage retention. Do not require publication acceptance or publisher trust for '
        'this private preparation. Emit only the declared result fields and schema, preserving '
        'the selected revision, full source tree, content tree and manuscript path. Asset entries '
        'are sorted by exact key and contain that key with its validated native pin. Report '
        'assets_verified true after successful private checks and public_delivery_verified false '
        'without anonymous public requests or public authorization writes. Report retention '
        'verified only for a nonempty asset set whose commitments all remain in the future at '
        'observation time. Derive the canonical origin from selected source policy when assets '
        'exist; an empty set has no asset origin and no retention assertion. This result is '
        'private qualification evidence, not a signed edition or a delivery grant.',
        (('schema','guavajam.publication-preparation.v1'),
         ('fields',('schema','revision','source_tree','content_tree','manuscript','assets_verified',
                    'public_delivery_verified','retention_verified','assets','asset_origin')))),
    Obligation('asset.network-policy', 'Independent private destination authority',
        ('Resolving asset DNS destinations with an optional operator policy file.',),
        'Read the file selected by the declared environment variable; an absent or empty selection '
        'grants no private destination authority. Require an absolute, resolved, regular nonsymlink '
        'path outside the first enclosing Git checkout, with none of the declared writable mode '
        'bits. Bound both the observed file size and actual bytes read. Decode UTF-8 JSON with '
        'exactly the declared origin and network-list fields. The origin must be a canonical '
        'HTTPS hostname under the shared native origin grammar. Require a list within the '
        'declared count bounds, containing strings parsed as strict networks by the pinned '
        'Python IP library. Reject host bits, a zero-length prefix, multicast, link-local and '
        'ranges whose first or last address is not private. A valid policy grants exceptions '
        'only to its exact hostname; it does not authorize another origin. Reject an invalid '
        'selected policy even when it names a different origin. Validate every DNS answer '
        'against public-address rules or that hostname-specific exception; one disallowed '
        'answer rejects the request. Publisher asset policy cannot supply this authority.',
        (('environment_variable','GUAVAJAM_ASSET_NETWORK_POLICY'),
         ('maximum_policy_bytes',16384),('fields',('origin','networks')),
         ('network_count_bounds',(1,32)),('forbidden_mode_bits',0o022))),
    Obligation('asset.retention-roots','Complete observed asset retention roots',
        ('Scanning one complete Git clone and its current GitHub publication roots for collection.',),
        'Require unmodified complete history without shallow state, grafts or replacement objects. '
        'Read all branch and open pull-request pages from the declared endpoints, require the '
        'ordinary publication branch, unique roots, full native Git identities and the declared '
        'root count bound. Fetch the exact remote tips without changing FETCH_HEAD. Retain all '
        'objects in publication ancestry, tip-tree blobs of remote and local branches and open '
        'pull requests, all index stages and regular tracked/untracked nonignored working files. '
        'Reject incomplete trees, submodules and missing objects. Local working paths must be '
        'regular, non-symlink files contained within the source checkout. '
        'Bound Git object count and separately bound total Git blob bytes and local working '
        'bytes; read local bytes no further than the bound plus one. Parse exact complete Git '
        'blob frames. Conservatively retain every digest matching the declared pattern after '
        'UTF-8 replacement decoding, JSON Unicode-escape, URL and HTML-entity normalization, '
        'including prose, code and old origins. Re-read remote roots after scanning and reject '
        'any drift. Do not execute source programs. Private drafts in other clones require '
        'independent retention; this scan cannot establish their absence or global quiescence.',
        (('maximum_remote_roots',1000),('maximum_git_objects',100_000),
         ('maximum_scan_bytes',256*1024*1024),
         ('fingerprint_pattern',r'(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])'),
         ('branch_endpoint','branches?per_page=100'),('pull_endpoint','pulls?state=open&per_page=100'))),
    Obligation('asset.collection-plan','Conservative collection and exact refresh',
        ('Planning collection, or sweeping while a trusted operator has paused root and storage writers.',),
        'Inventory both private asset and public release namespaces within the shared declared '
        'object bound. Group each recognized content key with all its versions, markers, pins '
        'and leases. Preserve any group carrying a permanent release record. A candidate must '
        'have no retained digest token, all timestamps strictly older than the declared grace '
        'interval, no legal hold and no future retention. Planning never deletes. An explicit '
        'apply re-scans roots and both storage namespaces before each candidate and requires '
        'the entire sorted stored-object group to equal its current eligible group. Reject '
        'changed roots, objects or leases instead of using a saved plan. Delete content before '
        'its delete markers, using deterministic identity/time ordering, and report the actual '
        'count. Failures preserve already completed effects for operator reconciliation. The '
        'caller must serialize other clones and writers; the checkout lock is only local.',
        (('grace_days',30),('maximum_objects',100_000))),
    Obligation('asset.collection-authorization','Explicit trusted maintenance dispatch gate',
        ('The asset CLI requests destructive collection.',),
        'Before constructing a deletion client, require the declared environment fields to '
        'identify Actions, the ordinary native publication ref, the selected repository, its '
        'declared maintenance workflow at that same ref and the declared manual dispatch event. '
        'The non-apply command uses preview mode and never gains delete mode. Keep the '
        'nonblocking checkout-local operator lock across collection. These checks neither '
        'grant provider permissions nor establish global writer/root quiescence; independent '
        'maintenance credentials and external serialization remain operator responsibilities.',
        (('environment_fields',(('actions','GITHUB_ACTIONS'),('ref','GITHUB_REF'),
           ('repository','GITHUB_REPOSITORY'),('workflow','GITHUB_WORKFLOW_REF'),('event','GITHUB_EVENT_NAME'))),
         ('actions_value','true'),('dispatch_event','workflow_dispatch'),
         ('workflow_path','.github/workflows/maintain-assets.yml'))),
    Obligation('asset.maintenance-request','Data-only trusted maintenance requests',
        ('Dispatching the declared collection or branch-retirement request through gh.',),
        'Resolve the canonical operator-selected repository. Read request values only from '
        'the declared mapping fields. Collection accepts only the declared apply spellings, '
        'using the selected operation names and defaulting to preview. Retirement requires '
        'a literal Git-valid nonpublication branch and a complete native Git object identity. '
        'Dispatch JSON on standard input to the workflow filename selected by the shared '
        'maintenance declaration, at the ordinary native publication branch rather than a '
        'feature branch. Preserve branch and head values as JSON data. A failed gh command '
        'fails the request without reporting captured provider details. Dispatching does '
        'not require S3 credentials and does not itself delete assets or branches.',
        (('environment_fields',(('apply','APPLY'),('branch','BRANCH'),('head','HEAD_SHA'))),
         ('apply_values',('','0','1')),('apply_value','1'),
         ('operations',(('preview','preview'),('apply','sweep'),('retire','retire'))))),
    Obligation('asset.branch-retirement','Exact-tip independent branch deletion',
        ('Retiring a reviewed branch through the trusted maintenance CLI dispatch gate.',),
        'Read branch, exact head and separate App token from the declared environment fields. '
        'Require a literal Git-valid nonpublication branch, complete native Git object identity '
        'and nonempty independent token. Reject the repository default branch and any open PR '
        'whose same-repository head or base uses the branch. Read the exact remote branch ref; '
        'only a failed lookup matching the declared missing-ref pattern is an already-absent '
        'success. Other lookup failures fail closed. A present ref must equal both the requested '
        'ref and exact reviewed head. Fetch that head and the native publication ref into the '
        'declared tracking prefix without changing FETCH_HEAD. Signed drafts may be retired; '
        'messages carry no retirement protocol. Push a compare-and-delete lease for that exact '
        'head, using the declared credential options and token environment field, never the '
        'token in arguments. A concurrent push fails rather than deleting the new tip. The '
        'CLI shares the collection dispatch gate and never requests storage credentials.',
        (('environment_fields',(('branch','RETIRE_BRANCH'),('head','RETIRE_HEAD_SHA'),('token','GUAVAJAM_ASSET_RETIRE_TOKEN'))),
         ('missing_ref_pattern',r'\bHTTP 404\b'),('tracking_prefix','refs/remotes/origin/'),
         ('credential_options',('-c','credential.helper=','-c','credential.https://github.com.helper=!gh auth git-credential')),
         ('token_environment','GH_TOKEN'))),
    Obligation('asset.maintenance-summary','Retirement fields and literal reporting',
        ('Reporting successful exact deletion or an already-absent branch.',),
        'Project the declared fields from the branch, reviewed head and selected outcome label. '
        'Print sorted JSON and, when the declared summary environment variable selects a file, '
        'append the indented JSON inside a pre element with HTML escaping. Never interpret '
        'branch text as Markdown fences or HTML, and never include the App token in the '
        'record. A summary describes this maintenance result, not publication acceptance.',
        (('fields',('branch','expected_head','retirement')),('deleted_label','deleted'),
         ('absent_label','already absent'),('summary_environment','GITHUB_STEP_SUMMARY'))),
)
