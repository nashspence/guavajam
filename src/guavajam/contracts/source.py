"""Core source-text and supporting-document promises; consumer conventions are separate."""
from .behavior import Obligation,obligation_map

OBLIGATIONS=obligation_map(
    Obligation("source.abstract","Optional bibliographic abstract",
        ("Validating a manuscript or supporting-document abstract.",),
        "When present, require a nonempty printable NFC text line without surrounding whitespace. "
        "Measure its declared bound in UTF-8 bytes, not characters.",
        (("maximum_bytes",4096),)),
    Obligation("source.markdown-bytes","Individual Markdown source input",
        ("Reading manuscript or supporting Markdown.",),
        "Read no more than one byte beyond the declared individual byte bound and reject larger input. "
        "Supporting documents require a regular non-symlink file at its canonical path.",
        (("maximum_bytes",8*1024*1024),)),
    Obligation("source.text-encoding","Source Markdown text",
        ("Checking source text before interpreting its body.",),
        "Require strict UTF-8 without a BOM, LF without carriage returns, exactly one terminal newline and NFC. "
        "Reject nonprinting controls other than tab, the declared prohibited code points and "
        "trailing horizontal whitespace. Literal code remains source text, not executable input.",
        (("prohibited_codepoints",(0x200b,0x202a,0x202b,0x202c,0x202d,0x202e,0x2066,0x2067,0x2068,0x2069)),)),
    Obligation("supporting.frontmatter","Supporting document identity",
        ("Parsing the front matter at the beginning of supporting GFM.",),
        "Require an opening and closing standalone three-hyphen delimiter and a mapping with unique declared fields. "
        "Require title as a nonempty printable NFC text line without surrounding whitespace within its UTF-8 byte bound; "
        "an optional abstract follows the shared bibliographic abstract rule. Title and abstract are YAML strings, "
        "not coerced scalar spellings. Optional metadata is a separately interpreted literal mapping; "
        "its labels do not replace the document title, abstract or publication provenance.",
        (("permitted_fields",("title","abstract","metadata")),("maximum_title_bytes",4096))),
    Obligation("supporting.literal-metadata","Literal supporting metadata",
        ("Reading importer metadata or supporting front matter.",),
        "Bound the complete YAML input in UTF-8 bytes and metadata mapping cardinality as declared. "
        "Require unique nonempty single-line labels. Preserve scalar spellings, field order and list order; "
        "values are literal scalar text or lists of scalar text, including empty and multiline text. "
        "Reject control characters, nested mappings/lists, complex labels, YAML aliases, anchors, directives and tags. "
        "Malformed input errors do not dump supplied values; labels carry no implicit Pandoc or publisher authority.",
        (("maximum_bytes",64*1024),("maximum_fields",64))),
    Obligation("supporting.paths","Supporting document addresses",
        ("Recognizing a supporting source path or same-edition document link.",),
        "Use one flat slug-named document beneath the declared directory with the declared suffix. "
        "A sibling slug plus suffix or the declared manuscript reference may carry an optional nonempty slug fragment. "
        "Reject other nesting, case changes, queries and percent-escaped or ambiguous relative addresses.",
        (("directory",("content","supporting")),("suffix",".md"),("manuscript_reference","../manuscript.md"))),
    Obligation("supporting.passages","Explicit supporting passage identity",
        ("Parsing top-level supporting content blocks.",),
        "Each top-level body block requires its own standalone explicit slug anchor using name or id. "
        "Lists and ordinary quotations are composite passages. Reject duplicate, dangling, nested or unattached anchors "
        "and collisions with automatic heading IDs. When nonempty metadata is present, its first unannotated anchor "
        "names a separate metadata block. The front-matter title supplies document identity without creating a body fragment."),
    Obligation("supporting.outline","Supporting document and quoted-response outlines",
        ("Parsing supporting body headings.",),
        "Require top-level anchored headings within the declared levels, without skipping a parent level. "
        "Headings are optional: ordinary anchored paragraphs are valid without a section. "
        "Each attributed responder quotation has an independent heading sequence starting beneath the document title; "
        "it neither supplies a missing authorial parent nor changes the author's outline.",
        (("minimum_level",2),("maximum_level",5))),
    Obligation("supporting.links","Supporting references and managed images",
        ("Validating links and images in supporting GFM.",),
        "Local fragments must identify existing explicit anchors. Accept canonical same-edition document addresses "
        "and HTTPS or mailto links under the shared source-link rules; an empty link target refers to the current document. "
        "Complete-work validation resolves document paths "
        "and stable fragments; accepting one file's syntax does not establish the existence of sibling targets. "
        "Images require the approved managed HTTPS asset origin and its image policy. Reject arbitrary relative "
        "references and active URL schemes."),
    Obligation("supporting.raw-forms","Restricted supporting GFM and title-only tooltips",
        ("Interpreting supporting raw markup.",),
        "Permit ordinary GFM text, literal code, lists, quotations, tables and math under the pinned parser. "
        "The only accepted authored HTML forms are standalone anchors, exact semantic times and balanced title-only spans. "
        "Tooltip titles must be nonempty single-line text without control characters within the declared character bound. "
        "Reject extra HTML attributes, arbitrary raw HTML, footnotes and forged publisher metadata markers.",
        (("maximum_tooltip_characters",4096),)),
    Obligation("supporting.semantic-time","Source-backed semantic times",
        ("Validating a time element and its visible label.",),
        "Require a real YYYY-MM-DD date or date-time with seconds, optional one-to-nine fractional digits and an "
        "explicit Z or numeric offset within the declared bounds. Reject the unknown offset -00:00, impossible dates/times "
        "and implicit local zones. Preserve source precision and zone without conversion. The plain-text label must be "
        "canonical: day abbreviated-month year, and for date-times the source clock and UTC zone; only explicit zero "
        "seconds may be omitted from the label. The element accepts only its datetime attribute.",
        (("minimum_offset_seconds",-12*3600),("maximum_offset_seconds",14*3600))),
    Obligation("supporting.quoted-responders","Explicit external responder attribution",
        ("Parsing an attributed top-level supporting quotation.",),
        "An assistant or responder annotation must precede an outermost nonempty quotation with individually anchored "
        "content, followed by one plain external-entity credit beginning with an em dash and space. "
        "Bound the full caption line and entity label in characters as declared. Reject nested speaker annotations, "
        "author/user/assistant role-only credits, whitespace-padded or structured field-list credits, and missing credits. "
        "Unquoted authorial text remains ordinary text; neither speaker nor model identity is inferred from prose. "
        "Preserve child source anchors and nested ordinary quotations.",
        (("maximum_caption_characters",320),("maximum_label_characters",310))),
    Obligation('source.snapshot-boundary','Regular committed source blobs',
        ('Materializing source from an explicitly selected Git revision.',),
        'Require the declared complete object identity and select only the declared source directory. '
        'Accept only regular Git blob entries with declared modes; reject symlinks, submodules, '
        'absolute paths, parent traversal, backslashes, C0 controls and malformed object identities '
        'or sizes. Copy selected blob bytes as data, including executable-mode supplements, without '
        'executing repository programs or consulting mutable checkout files, smudge filters or export '
        'attributes. Disable replacement objects, grafts and Git hooks for framed object reads. '
        'Publication signatures and trust are checked at their separate authority boundary.',
        (('directory',('content',)),('regular_modes',('100644','100755')),
         ('object_identity_pattern',r'[0-9a-f]{40}'))),
    Obligation('source.snapshot-budgets','Bounded source snapshot operation',
        ('Allocating a disposable snapshot of selected source blobs.',),
        'Apply the declared individual blob ceiling and default aggregate byte, file-count and '
        'deadline budgets. Require positive explicit budgets and reject a deadline beyond its '
        'declared maximum. Count every selected entry and its declared size before materializing '
        'blobs; reject excess rather than silently truncating the source. Close the SQLite inventory '
        'and remove the disposable snapshot directory when its context exits.',
        (('maximum_blob_bytes',20*1024*1024),('default_total_bytes',16*1024**3),
         ('default_files',100_000),('default_timeout_seconds',900),('maximum_timeout_seconds',43200))),
    Obligation('source.framed-reading','Bounded framed Git object reading',
        ('Reading selected Git tree and blob streams.',),
        'Use one tree reader and one framed batch blob reader, with the declared I/O and frame '
        'bounds. Check each returned object identity, type and size, exact byte count and terminal '
        'separator. Reject truncated or trailing data and failed or timed-out children. Keep the '
        'ordered repeatable path inventory in SQLite with disk temporary storage and the declared '
        'cache setting. Close pipes and terminate then kill unfinished children using the declared '
        'grace interval. Check diagnostic file size before reads and on successful process completion; '
        'the rejection threshold is not a filesystem quota.',
        (('io_bytes',64*1024),('maximum_tree_frame_bytes',8192),('maximum_batch_header_bytes',128),
         ('maximum_diagnostic_bytes',65536),('termination_grace_seconds',3),('inventory_cache_kib',2048))),
    Obligation('source.local-images','Tracked passive local manuscript images',
        ('Validating local image files and manuscript image references.',),
        'Local manuscript images belong beneath the declared directory. Every tracked file there '
        'has components matching the declared name grammar and is a regular file at its canonical '
        'non-symlink path. Reuse the shared asset image MIME, individual byte and real image/passive '
        'SVG validation; read at most its byte limit plus one. Require image alternative text and '
        'a tracked existing destination. Supporting images retain their separately owned managed '
        'HTTPS policy. Accepting image bytes grants no authorship or licensing authority.',
        (('directory',('content','assets')),('name_pattern',r'[a-z0-9][a-z0-9._-]*'))),
    Obligation('source.local-references','References inside committed source',
        ('Resolving local links and image references during complete-work validation.',),
        'Resolve decoded relative paths beneath content and require their destinations to exist. '
        'Reject raw absolute paths and backslashes, queries and resolved escapes outside content; referenced files '
        'must belong to the tracked source set. For indexed Markdown destinations, resolve supplied '
        'decoded fragments against the appropriate explicit/stable anchor inventory. Supporting '
        'document links with a path require a declared document, rather than an arbitrary passive '
        'supplement. Non-Markdown regular supplements remain data; external HTTPS references do '
        'not establish byte preservation. Native private capture inputs remain excluded by the '
        'separate source-custody rule.'),
    Obligation('source.work-profile','Manuscript parser profile',
        ('Validating the work manuscript and other tracked Markdown sources.',),
        'Require content/manuscript.md as the main work document. Read the declared Markdown '
        'suffixes through the declared Pandoc reader, fail on parser warnings and invalid JSON, '
        'and use the declared exact Pandoc version when version enforcement is requested. '
        'Passive non-Markdown files do not replace the manuscript. Source syntax validation '
        'does not establish truth, authorship, rights ownership or publisher trust.',
        (('markdown_suffixes',('.md','.markdown')),
         ('pandoc_reader','gfm+tex_math_dollars+raw_html+yaml_metadata_block'),('pandoc_version','3.12.1'))),
    Obligation('source.work-frontmatter','Literal bounded manuscript YAML',
        ('Reading the front matter at the start of a manuscript.',),
        'Require an opening --- on line one and an exact closing --- line. Count the opening '
        'delimiter and intervening metadata lines against the declared line bound. Require '
        'exactly one blank separator and a nonempty body. Parse one mapping with unique string '
        'keys, literal single-line string values and only the supported block authors, keywords, '
        'subjects and identifiers collections at their required indentation. Reject ambiguous '
        'non-string YAML scalars, duplicate keys, aliases, anchors, tags, directives, flow '
        'collections, arbitrary nesting and folded or literal multiline scalars. Compare Pandoc '
        'metadata keys and supported collection shapes with the source; preserve literal author, '
        'abstract and subject spellings instead of interpreting them as Markdown identity.',
        (('maximum_lines',128),)),
    Obligation('source.work-metadata','Required and optional manuscript fields',
        ('Validating the manuscript metadata mapping.',),
        'Require exactly the declared required fields and permit only declared optional fields. '
        'Required values are nonempty strings and schema equals the declared identifier. Require '
        'an accepted rights spelling and reviewed manuscript language matching the declared '
        'pattern. Optional schema_type must be one of the declared values. Validate authors, '
        'abstract, identifiers and subject declarations through their shared native owners. '
        'Metadata supplies the work title; the body does not repeat an H1 title.',
        (('required_fields',('schema','title','language','rights')),
         ('optional_fields',('author','author_orcid','authors','identifiers','abstract','schema_type','keywords','subjects')),
         ('schema','guavajam.work.v1'),
         ('rights',('Apache-2.0','all-rights-reserved','CC-BY-4.0','CC-BY-ND-4.0','CC-BY-NC-ND-4.0','CC0-1.0')),
         ('language_pattern',r'[a-z]{2,3}(?:-[A-Z]{2})?\Z'),
         ('schema_types',('CreativeWork','ScholarlyArticle')))),
    Obligation('source.work-authors','Ordered literal authorship',
        ('Reading the author or authors manuscript declaration.',),
        'Require exactly one authorship representation: a single author with optional author_orcid '
        'or a nonempty ordered authors list within the declared count. Ordered entries require '
        'name and only declared fields; their plain names obey the declared UTF-8 byte ceiling. '
        'Both forms require nonempty printable NFC names without surrounding whitespace. '
        'Validate optional ORCIDs through the shared identifier grammar and check digit; an '
        'ORCID can belong to only one ordered author. Preserve declared names and order; '
        'normalizing single authorship for consumption does not add another identity field.',
        (('maximum_authors',32),('maximum_ordered_name_bytes',512),('ordered_fields',('name','orcid')))),
    Obligation('source.work-identifiers','Offline bibliographic identifier grammar',
        ('Validating a supplied work identifier map or author ORCID.',),
        'A supplied work identifier map is nonempty and contains only the declared namespaces. '
        'Values are nonempty single-line strings without surrounding whitespace. Require a bare '
        'lowercase DOI, bare OpenAlex W-ID, bare Wikidata Q-ID, unversioned new or old arXiv '
        'identifier, or formatted ORCID as appropriate to the declared patterns. New arXiv dates '
        'start in April 2007: use four sequence digits through 2014 and five from 2015. Check '
        'the ORCID ISO 7064 MOD 11-2 check digit, including X. These are offline syntax checks, '
        'not registry lookup, ownership or publication acceptance.',
        (('work_namespaces',('concept_doi','arxiv','openalex','wikidata')),
         ('doi_pattern',r'10\.[0-9]{4,9}/[a-z0-9][a-z0-9._;()/:+%-]*\Z'),
         ('arxiv_new_pattern',r'[0-9]{2}(?:0[1-9]|1[0-2])\.[0-9]{4,5}\Z'),
         ('arxiv_old_pattern',r'[a-z][a-z0-9.-]*/[0-9]{7}\Z'),
         ('openalex_pattern',r'W[1-9][0-9]*'),('wikidata_pattern',r'Q[1-9][0-9]*'),
         ('orcid_pattern',r'[0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{3}[0-9X]'))),
    Obligation('source.work-subjects','Literal keyword and subject declarations',
        ('Validating optional keywords and subjects manuscript fields.',),
        'Each supplied collection is a nonempty list within the declared count. Keywords are '
        'literal printable NFC lines, within the declared UTF-8 byte limit and without surrounding '
        'whitespace. Each subject is a mapping requiring subject and only declared fields. '
        'All subject values are literal strings; URI fields use their separate declared byte limit '
        'and absolute URI validation, and language follows the declared subject-language pattern. '
        'Retain spelling, case, order, scheme and language provenance. Do not prescribe a taxonomy, '
        'merge equal labels, infer equivalence, dereference terms or assert vocabulary membership.',
        (('maximum_terms',32),('maximum_term_bytes',512),('maximum_uri_bytes',2048),
         ('fields',('subject','subject_scheme','scheme_uri','value_uri','classification_code','language')),
         ('language_pattern',r'[A-Za-z]{1,8}(?:-[A-Za-z0-9]{1,8})*\Z'))),
    Obligation('source.subject-uri','Absolute subject identifier syntax',
        ('Checking scheme_uri and value_uri subject values offline.',),
        'Match the declared absolute URI and component grammars with valid two-hex-digit percent '
        'escapes. Parse path, query, fragment and optional authority separately. Validate userinfo, '
        'registered or bracketed host spelling and a numeric optional port; reject malformed '
        'brackets, stray authority characters and extra userinfo separators. The declared web '
        'schemes require a hostname. URNs and other absolute schemes remain permitted. '
        'Syntactic acceptance does not make an identifier a safe clickable web link; consumers '
        'apply their own presentation policy and never dereference these identifiers implicitly.',
        (('uri_pattern',r"[A-Za-z][A-Za-z0-9+.-]*:[A-Za-z0-9._~:/?#\[\]@!$&'()*+,;=%-]+\Z"),
         ('registered_name_pattern',r"[A-Za-z0-9._~!$&'()*+,;=%-]*"),
         ('userinfo_pattern',r"[A-Za-z0-9._~!$&'()*+,;=:%-]*\Z"),
         ('path_pattern',r"[A-Za-z0-9._~!$&'()*+,;=:@/%-]*\Z"),
         ('query_fragment_pattern',r"[A-Za-z0-9._~!$&'()*+,;=:@/?%-]*\Z"),
         ('hostname_required_schemes',('http','https')))),
    Obligation('source.manuscript-outline','Stable manuscript heading identity',
        ('Checking the manuscript outline against parsed Pandoc headings.',),
        'The title belongs in metadata; body headings start at H2, do not skip levels and use '
        'ATX syntax. A headingless body remains valid. Require a unique standalone anchor matching '
        'the declared grammar before every heading; its predecessor scan skips at most the '
        'declared number of blank lines. Reject unattached or duplicate anchors and duplicate '
        'rendered heading IDs. Require source heading counts and levels to match the AST, '
        'excluding Setext and nested headings. Explicit stable anchors, rather than derived '
        'browser heading IDs, identify manuscript passages and local citation destinations.',
        (('anchor_pattern',r'<a id="([a-z][a-z0-9]*(?:-[a-z0-9]+)*)"></a>\Z'),
         ('maximum_blank_lines_after_anchor',2))),
    Obligation('source.manuscript-code','Literal code during manuscript syntax checks',
        ('Recognizing visible manuscript lines before source/AST agreement checks.',),
        'Recognize fenced code with the declared opening grammar. Close with the same character '
        'and at least the opening run length; reject an unclosed fence. Hide fenced content '
        'and four-space-indented lines from heading, anchor, note and math syntax checks. '
        'Mask inline code spans with equal-length backtick runs and reject unmatched runs. '
        'Code examples remain literal data; they do not declare passages or execute programs.',
        (('fence_pattern',r'^ {0,3}(`{3,}|~{3,})'),)),
    Obligation('source.manuscript-math','Exact source math delimiters',
        ('Validating manuscript math syntax and parsed math nodes.',),
        'Use paired unescaped dollars for inline math and a standalone $$ line to open and '
        'close display math. Reject unmatched inline dollars, unclosed display math, adjacent '
        'inline dollars and the declared prohibited delimiter spellings outside literal code. '
        'Escaped currency dollars remain text. Require exact inline/display math counts in '
        'source and AST. Reject the declared TeX equation-label commands in parsed math; '
        'ignore TeX comments and distinct control words. Stable heading anchors supply '
        'published equation labels instead.',
        (('prohibited_inline_delimiters',(r'\(',r'\)',r'\[',r'\]')),
         ('prohibited_equation_commands',(r'\tag',r'\label')))),
    Obligation('source.manuscript-notes','Resolved manuscript note markers',
        ('Comparing visible manuscript note references with definitions and parsed notes.',),
        'Use the declared reference and definition grammars outside literal code. Reject '
        'duplicate definitions, unresolved references and unused definitions. Definitions '
        'are not counted as their own references. Require the number of parsed Pandoc Note '
        'nodes to equal the visible source reference count.',
        (('reference_pattern',r'\[\^([a-z0-9]+(?:-[a-z0-9]+)*)\]'),
         ('definition_pattern',r'^\[\^([a-z0-9]+(?:-[a-z0-9]+)*)\]:[ \t]+'))),
    Obligation('source.manuscript-html','Narrow manuscript raw HTML',
        ('Inspecting raw HTML in the parsed manuscript body.',),
        'Allow only the exact standalone stable section anchors owned by the manuscript '
        'outline. Require parsed raw HTML to contain exactly their opening and closing tags. '
        'Reject arbitrary raw HTML, extra attributes and inline anchor markup. Literal HTML '
        'examples inside code remain code; supporting documents have a separately owned '
        'raw-form grammar.'),
    Obligation('source.table-captions','Proven top-level manuscript table captions',
        ('Normalizing an optional caption after a manuscript GFM pipe table.',),
        'Require the declared unindented prefix followed by nonempty plain text on one '
        'standalone line, exactly one blank line after a top-level GFM pipe table. Reject '
        'the declared markup characters, non-text parsed inlines, entities, multiline or '
        'malformed directives, nested targets and intervening or ambiguous source material. '
        'Code, quotations and metadata are literal contexts. Prove complete source/AST '
        'correspondence and the exact table boundary with independent marker parses before '
        'moving the author-owned label into Pandoc native Table Caption. Preserve every '
        'other AST value; fail without partial normalization on uncertain parses. Captionless '
        'tables and ordinary prose keep their original AST.',
        (('prefix',': Table '),('markup_pattern',r"[*_~\[\]`$<>\\\t]"))),
    Obligation('source.private-json','Content-based private capture recognition',
        ('Recognizing already supplied JSON bytes at the private-input custody boundary.',),
        'Decode JSON using its UTF-8, UTF-16 or UTF-32 representation. Inspect an object or '
        'each object in a top-level list. Recognize a private archive when the declared marker '
        'field equals the declared archive schema, or when the declared mapping field is an '
        'object, any declared selection field is present, and at least one mapping node is '
        'an object containing every declared node field. These are recognition criteria, not '
        'validation of the archive or service graph. Names and filename extensions do not '
        'establish custody. Malformed JSON is ordinary data; parser recursion exhaustion fails '
        'inspection. Byte and path-reading limits belong to the separate inspection boundary.',
        (('marker_field','schema'),('archive_schema','chatgpt.conversation-archive.v1'),
         ('mapping_field','mapping'),('selection_fields',('current_node','conversation_id')),
         ('node_fields',('message','parent')))),
    Obligation('source.private-archives','Bounded private capture ZIP transports',
        ('Inspecting a ZIP transport before an ordinary-data custody result.',),
        'Recognize the declared hexadecimal ZIP signatures, including damaged headers, or a '
        'ZIP identified by the standard parser, including one with a prepended stub. Inspect '
        'members as bytes without extraction and recognize JSON or nested ZIPs regardless of '
        'member names. Permit only the declared compression methods and reject encryption. '
        'Start nesting depth at zero and reject an archive at or above the declared maximum. '
        'Share one member/expanded-byte budget across nested archives. A recognized capture '
        'can stop inspection immediately; an ordinary result requires complete inspection. '
        'Corrupt, truncated or otherwise uninspectable archives fail with generic diagnostics '
        'that expose neither private member paths nor contents.',
        (('zip_signatures',('504b0304','504b0506','504b0708','504b0606')),
         ('compression_methods',(0,8)),('maximum_depth',3))),
    Obligation('source.private-inspection','Shared custody budgets and publication exclusion',
        ('Inspecting a tracked publication path or validating opaque asset bytes.',),
        'Reuse the native asset individual-byte bound for the outer archive and each expanded '
        'member; reuse the non-media asset reference count and aggregate-byte bound for archive '
        'members and expanded bytes. Check member counts, compression, declared member size '
        'and aggregate expansion before reading that member; read at most the member bound '
        'plus one and require the exact declared size. A path read uses its caller-selected '
        'JSON byte bound plus one. Reject an oversized .json path or a prefix that could '
        'begin an object/list in UTF-8/16/32, including byte-order marks or a prefix containing '
        'only encoding padding and JSON whitespace. Oversized non-JSON data can remain '
        'ordinary. Source validation and opaque-asset validation reject recognized captures; '
        'neither a renamed path nor an archive transport authorizes publication.'),
)
