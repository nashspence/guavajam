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
)
