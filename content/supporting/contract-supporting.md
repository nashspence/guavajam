---
title: "Supporting document format"
abstract: "The title, abstract, literal metadata, stable block anchors and same-edition references of supporting GFM."
metadata:
  type: contract element
  component: "guavajam"
  basis: authored
---

<a name="metadata"></a>

<a name="purpose"></a>

A *supporting document* is a separately addressable part of a work. Its *metadata* is the set of fields that describes it; an *anchor* names a passage so a link or citation can return to it. These rules preserve the document and its passages within an exact edition.

<a name="front"></a>

## Document identity and metadata

<a name="rules"></a>

A supporting document occupies a flat `content/supporting/<slug>.md` path. Its *front matter*, the descriptive fields at the beginning of the file, requires title, permits an abstract, and may contain a metadata map. Title and abstract are plain single-line text; their maximum size is 4 KiB each. Metadata is a map of at most 64 unique nonempty single-line labels and literal strings or lists of strings, within 64 KiB. YAML aliases, anchors, directives, tags and nested structures are rejected. Scalar spelling and list order are preserved.

<a name="example"></a>

```markdown
---
title: Site observations
abstract: Notes about the recorded observation.
metadata:
  subject: shoreline
  conditions: [low tide, calm wind]
---

<a name="metadata"></a>

<a name="observation"></a>

The tide was low at the recorded observation.
```

<a name="identity"></a>

The first explicit unannotated anchor identifies the metadata block when fields are present. Every following top-level body block has its own explicit stable anchor. Headings use H2–H5 with a coherent outline; automatic heading IDs cannot collide with explicit anchors. Metadata describes the document and remains separate from edition provenance.

<a name="software-convention"></a>

For this software work, each supporting document declares lowercase `type`, `component` and `basis` fields. Its type is either `guided workflow` or `contract element`; its basis is `authored` or `generated`. The manuscript introduces each workflow, and the workflows lead to the contract elements they use. A reusable task with a clear starting point and useful result belongs in its own workflow. These editorial rules help readers find their way; the general supporting-document format continues to preserve arbitrary literal labels and values.

<a name="workflow-compatibility"></a>

Each guided workflow records a completed use of the software. Its lowercase `os`, `architecture` and `shell` fields describe the conditions of that use. `browser` and `storage` name those parts when the workflow depends on them. When commands run in a container, `host` names the operating system running that container. These fields form one tested combination; they are single values, not independent lists of possible combinations. The workflow links to its commands, observations and inputs. Reusable prerequisites must establish the starting conditions of the next workflow. A changed procedure or additional environment needs its own exercise before it becomes a guided workflow. Broader interface declarations belong in contract elements.

<a name="references"></a>

## References and passages

<a name="reference-rules"></a>

A local fragment identifies an existing explicit anchor. A canonical sibling document path, or ../manuscript.md, optionally followed by a stable fragment, identifies another document in the same committed edition. Other relative links, queries, ambiguous escapes and paths outside the work are rejected; external HTTPS and mail links remain available under the native rules. Images require the approved managed HTTPS origin. A complete-work check resolves document references; syntax acceptance of a single file does not establish that its targets exist.

<a name="forms"></a>

Supporting GFM preserves literal code, text, tables, math and supported attributed quotations, semantic times and title-only tooltips under its native rules. It does not execute HTML or allow arbitrary interactive programs. Exact syntax and negative examples are maintained by the [supporting validator](https://github.com/nashspence/guavajam/blob/22934734b68e5cb1902601f6632b62600e77c36d/src/guavajam/supporting_gfm.py) and [metadata parser](https://github.com/nashspence/guavajam/blob/22934734b68e5cb1902601f6632b62600e77c36d/src/guavajam/supporting_metadata.py). See [Work source](contract-work-source.md), [Publisher trust and citations](contract-trust.md) and [native declarations](reference-source-contract.md).
