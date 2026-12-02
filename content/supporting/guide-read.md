---
title: "Reading and discovering works"
abstract: "Generate an exact edition or a collection, use metadata to find documents, and keep derived views replaceable."
metadata:
  Kind: Guide
  Topic: ["Reading","Discovery","Publication"]
  Component: "a-guavajam-static-website-generator"
---

<a name="metadata"></a>

<a name="read"></a>

## Read a work

<a name="render"></a>

The optional static website generator consumes independently verified source. It does not define publication identity. A reader may open an exact edition, its manuscript, supporting documents, contents, citations and source downloads.

<a name="site-example"></a>

```sh
a-guavajam-static-website-generator site --repo ./work \
  --output ../site --ssh-allowed-signers ../allowed-signers
```

<a name="site-detail"></a>

Use [render](reference-generator-render.md) for one exact revision, [site](reference-generator-site.md) for accepted history, and [update](reference-generator-update.md) for atomic periodic updates. Retain independent trust and checkpoints. See [Reader representations](contract-views.md).

<a name="collections"></a>

## Discover several works

<a name="index-detail"></a>

An index contains repository locations, not publisher authority. Keep per-repository trust separately. Use [index initialization](reference-generator-init.md) for the optional GitHub index starter, or provide an existing index and trust file to [index](reference-generator-index.md). See [Collections and feeds](contract-index.md).

<a name="search"></a>

## Choose the question before searching

<a name="search-detail"></a>

Document titles and abstracts describe what each document addresses. Document metadata enables literal categorical filtering; work keywords and subjects describe the work. Search across versions, documents and passages within the appropriate scope. A hit identifies a passage or metadata declaration, not an independent verification of the assertion. See [Discovery and search](contract-search.md).

<a name="preview"></a>

## Review without publishing

<a name="preview-detail"></a>

Use [preview](reference-generator-preview.md) or [preview-docker](reference-generator-preview-docker.md) to examine a committed draft. Keep private assets behind isolated authenticated access and use read-only credentials. Preview output is not an accepted public edition. See [Deployment and preview](contract-deployment.md).
