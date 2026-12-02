---
title: Core source and package facts
abstract: Native core constants and validated metadata vocabulary.
---

<a name="scope"></a>

Generated from core package metadata, constants and a work sample checked by the native validator. This is the declared core CLI scope; optional implementations own their commands and behavior.

<a name="facts"></a>

```json
{
  "assets": {
    "image_mime_types": {
      "jpeg": "image/jpeg",
      "jpg": "image/jpeg",
      "png": "image/png",
      "svg": "image/svg+xml",
      "webp": "image/webp"
    },
    "max_assets": 128,
    "max_image_bytes": 10485760,
    "max_total_bytes": 104857600
  },
  "package": {
    "entry_points": {
      "guavajam": "guavajam.cli:main"
    },
    "name": "guavajam",
    "version": "0.1.0"
  },
  "scope": "guavajam.core.cli.v1",
  "source": {
    "catalog_schema": "guavajam.catalog.v1",
    "publication_ref": "refs/heads/guavajam",
    "rights": [
      "Apache-2.0",
      "CC-BY-4.0",
      "CC-BY-NC-ND-4.0",
      "CC-BY-ND-4.0",
      "CC0-1.0",
      "all-rights-reserved"
    ],
    "work_identifiers": [
      "arxiv",
      "concept_doi",
      "openalex",
      "wikidata"
    ],
    "work_schema": "guavajam.work.v1"
  }
}
```
