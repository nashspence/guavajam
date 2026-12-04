---
title: "Discovery, metadata and search scopes"
abstract: "How the supplied generator derives independently scoped search representations and literal metadata facets."
metadata:
  type: contract element
  component: "a-guavajam-static-website-generator"
  basis: authored
---

<a name="metadata"></a>

<a name="purpose"></a>

A search *scope* is the part of a collection you choose to examine, such as one edition or one document. A *facet* is a filter based on a declared field and value. [Website generation and search](guide-read.md) shows how to use those boundaries.

<a name="scope"></a>

## Select a scope

<a name="scope-detail"></a>

Collection discovery, work history, edition documents and passages are distinct scopes. Latest bibliography describes the selected latest accepted edition, not an amalgam of previous metadata. Search exposes evidence for text matches and links to exact edition, document and passage. No filter or index hit is independent proof of an assertion.

<a name="literal-fields"></a>

## Literal metadata

<a name="metadata-detail"></a>

Work keywords and subject declarations keep their exact spelling. Document metadata fields and lists supply categorical facets; the implementation does not infer synonyms or a hierarchy of topics. A document's abstract and title help readers choose a document; passage text belongs to passage search.

<a name="software-fields"></a>

This software work uses lowercase metadata labels. Choose `type` with value `guided workflow` for a task, or `contract element` for an exact rule or declaration. Choose `component` to narrow the software covered, and `basis` with value `authored` or `generated` to distinguish authored text from text generated from native definitions. A generated command reference also records its component's `version`. These are declarations in this work, not special document classes built into GuavaJam. Other works may use their own labels and values, including case-sensitive names.

<a name="transport"></a>

## Derived search representations

<a name="transport-detail"></a>

The generator uses bounded physically scoped SQLite and optional compressed chunk transport. guavajam.search-chunks.v1 and guavajam.search-facets.v1 describe current transport and option representations; their internal database tables, caches and picker state do not define source or citation identity. Loading, filtering and activation must not silently select incomplete or mismatched data. Static navigation remains available without search JavaScript.

<a name="browser-runtime"></a>

A plain Python installation supplies static directories and downloadable search databases. Interactive filtering also needs the pinned SQLite browser runtime, the code that lets a browser query those databases. Source builds can provide its directory through `GUAVAJAM_SQLITE_WASM_DIR`; `GUAVAJAM_REQUIRE_SEARCH=1` makes a missing runtime fail the build. The supplied Docker and Pages configurations include this preparation. Follow [Browser search setup](guide-search.md) for a local source installation, then serve the generated site over HTTP as shown in [Website generation and search](guide-read.md#serve).

<a name="owners"></a>

See native [scoped search tests](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/some-implementations/a-guavajam-static-website-generator/tests/test_scoped_search.py), [facet tests](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/some-implementations/a-guavajam-static-website-generator/tests/test_facet_options.py), [browser search journey](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/some-implementations/a-guavajam-static-website-generator/tests/test_search_browser.mjs), [Reader representations](contract-views.md) and [Collection index](contract-index.md).
