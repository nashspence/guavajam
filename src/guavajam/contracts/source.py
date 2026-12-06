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
)
