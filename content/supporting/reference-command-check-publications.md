---
title: guavajam check-publications
abstract: Audit accepted content changes using repository-external publisher trust.
metadata:
  type: contract element
  component: guavajam
  version: 0.1.0
  basis: generated
---

<a name="metadata"></a>

<a name="usage"></a>

```text
usage: guavajam check-publications [-h] [--ref REF] [--base BASE] [--offline] [--all]
                                   [--require-retention]
```

<a name="arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `--ref` | Publication history ref to inspect. | Optional | `refs/heads/guavajam` | — |
| `--base` | Exact previous accepted tip; may be supplied by GUAVAJAM_BASE_SHA. | Optional | `` | — |
| `--offline` | Verify source and signatures without public asset requests. | Optional | no | — |
| `--all` | Inspect the complete selected history. | Optional | no | — |
| `--require-retention` | Require current verified Object Lock protection for every asset. | Optional | no | — |
