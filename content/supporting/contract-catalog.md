---
title: "Catalog format"
abstract: "The exact accepted-edition sequence and selected history tip retained by a consumer."
metadata:
  type: contract element
  component: "guavajam"
  basis: authored
---

<a name="metadata"></a>

<a name="purpose"></a>

A *catalog* records the editions a reader has accepted and the history tip they last checked. Keeping that record lets the reader detect an attempt to replace previously seen history. Follow [Checking a publication](guide-publish.md) to create and update it.

<a name="schema"></a>

## Catalog record

<a name="table"></a>

| Field | Type and meaning |
| --- | --- |
| schema | Exact string guavajam.catalog.v1 |
| hash_algorithm | Exact string sha1 |
| tip | Full lowercase 40-character Git commit identity |
| editions | Ordered list of edition records; at most 10,000 |

<a name="edition"></a>

| Edition field | Type and meaning |
| --- | --- |
| revision | Unique full Git commit identity |
| tree | Full Git tree identity for the committed content |
| published | Calendar date in YYYY-MM-DD form |
| message | UTF-8 commit message, at most 65,536 bytes |

<a name="constraints"></a>

No other fields are accepted in either record. The canonical encoded catalog is at most 16 MiB. Discovery establishes the order and actual identities from Git; parsing a well-formed catalog alone is not proof of acceptance. Compare the full previous ordered prefix and first-parent tip against verified history. An empty editions list need not imply a nonexistent history.

<a name="example"></a>

```json
{"schema":"guavajam.catalog.v1","hash_algorithm":"sha1","tip":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","editions":[]}
```

<a name="example-note"></a>

The example is only a syntactic record with a synthetic SHA; it is not verified evidence of an actual repository.

<a name="owners"></a>

See [native catalog validator](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/src/guavajam/catalog.py), [catalog export](reference-command-catalog-export.md), [publication history](contract-publication.md) and [continuity tests](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/tests/guavajam/test_catalog_export.py).
