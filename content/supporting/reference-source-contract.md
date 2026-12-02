---
title: 'Native reference: Native source declarations'
abstract: The current source vocabulary and bounded image declarations used by the native validators.
metadata:
  Component: guavajam
  Basis: Native-generated
---

<a name="metadata"></a>

<a name="context"></a>

Native-generated vocabulary and limits for GuavaJam 0.1.0. These declarations take precedence over authored examples. They are not the complete validation grammar; use the native validators and their executable tests for behavioral requirements. See [software versions](reference-distributions.md#versions).

<a name="facts"></a>

| Declaration | Native values |
| --- | --- |
| Work format | `guavajam.work.v1` |
| Publication ref | `refs/heads/guavajam` |
| Catalog format | `guavajam.catalog.v1` |
| Required work fields | `language`, `rights`, `schema`, `title` |
| Additional work fields | `abstract`, `author`, `author_orcid`, `authors`, `identifiers`, `keywords`, `schema_type`, `subjects` |
| Rights | `Apache-2.0`, `CC-BY-4.0`, `CC-BY-NC-ND-4.0`, `CC-BY-ND-4.0`, `CC0-1.0`, `all-rights-reserved` |
| Work identifiers | `arxiv`, `concept_doi`, `openalex`, `wikidata` |
| Subject fields | `classification_code`, `language`, `scheme_uri`, `subject`, `subject_scheme`, `value_uri` |
| Media fields | `id`, `kind`, `src`, `title`, `transcript` |
| Video-specific fields | `captions`, `label`, `language`, `poster`, `sound` |
| Asset pin fields | `byte_count`, `content_type`, `etag`, `extension`, `retain_until`, `retention_mode`, `schema`, `sha256`, `version_id` |

<a name="asset-limits"></a>

Image bytes: 10485760; asset count: 128; aggregate bytes: 104857600. See the asset contract for scope and media exceptions.

<a name="image-types"></a>

| Extension | Media type |
| --- | --- |
| `jpeg` | `image/jpeg` |
| `jpg` | `image/jpeg` |
| `png` | `image/png` |
| `svg` | `image/svg+xml` |
| `webp` | `image/webp` |
