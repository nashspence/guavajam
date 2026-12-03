---
title: "Work source and manuscript metadata"
abstract: "The committed work boundary, required bibliography, optional declarations and manuscript passage identity."
metadata:
  type: contract element
  component: "guavajam"
  basis: authored
---

<a name="metadata"></a>

<a name="purpose"></a>

The *source* is the saved material from which a work can be read or presented. Its *manuscript* is the main document. These rules define the saved files, descriptive fields and passage names. Follow [Create your first work](guide-compose.md) to assemble a small example.

<a name="boundary"></a>

## Source boundary

<a name="boundary-rules"></a>

A work uses `content/manuscript.md` and zero or more flat `content/supporting/<slug>.md` documents; other tracked regular files may be passive inputs. Markdown source is strict UTF-8 with LF and one terminal newline. Committed source excludes symlinks and submodules. Verification reads exact Git blobs, never the mutable checkout or repository programs.

<a name="fields"></a>

## Work metadata

<a name="field-table"></a>

| Field | Requirement and meaning |
| --- | --- |
| schema | Required; guavajam.work.v1 |
| title | Required; title of the work |
| language | Required; reviewed language tag |
| rights | Required; accepted rights declaration |
| author / authors | Exactly one single author or ordered author list |
| author_orcid | Optional with single author |
| abstract | Optional literal single line, at most 4 KiB |
| identifiers | Optional map of supported work identifier keys |
| schema_type | Optional CreativeWork or ScholarlyArticle |
| keywords | Optional list of literal subject terms |
| subjects | Optional list of declared subject records |

<a name="authors"></a>

Ordered authors use mappings containing name and optionally orcid; no duplicate ORCID, and at most 32 authors. Single-author and ordered forms are mutually exclusive. Keywords and subjects have at most 32 entries; each term is a nonempty literal line, at most 512 UTF-8 bytes. Subject records require subject and may declare subject_scheme, scheme_uri, value_uri, classification_code and language. URI fields are absolute, validated as syntax rather than dereferenced authority. See [native declarations](reference-source-contract.md#facts).

<a name="example"></a>

```yaml
schema: guavajam.work.v1
title: Observations of an estuary
author: Example Author
language: en
rights: CC-BY-4.0
keywords:
  - Estuaries
```

<a name="body"></a>

## Manuscript body

<a name="body-rules"></a>

The manuscript uses the pinned GFM/Pandoc profile. Headings start at H2 and carry explicit stable `<a id="...">` anchors. Use ordinary paragraphs, lists, code, quotations, supported table captions, math and notes. A heading's derived browser ID is not its citation identity. Raw HTML is restricted to the native source grammar. Links to declared documents and passive supplements resolve within committed source; local image inputs have additional restrictions. [Supporting documents](contract-supporting.md) have a different block-level anchor rule.

<a name="evidence"></a>

Source validation checks structure and declarations, not truth, authorship rights or independent publisher trust. The [native work field and source validator](https://github.com/nashspence/guavajam/blob/22934734b68e5cb1902601f6632b62600e77c36d/src/guavajam/validate_sources.py) and [source contract tests](https://github.com/nashspence/guavajam/blob/22934734b68e5cb1902601f6632b62600e77c36d/tests/guavajam/test_gfm_source_contract.py) govern exact acceptance.
