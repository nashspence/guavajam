---
title: guavajam check-publications
abstract: Native command syntax and parser defaults.
---

<a name="scope"></a>

Generated from the native `guavajam check-publications` parser. This reference describes syntax; the manuscript explains tasks, trust, outputs and failures.

<a name="usage"></a>

```text
usage: guavajam check-publications [-h] [--ref REF] [--base BASE] [--offline] [--all]
                                   [--require-retention]

Audit accepted content changes using repository-external publisher trust.

options:
  -h, --help           show this help message and exit
  --ref REF
  --base BASE
  --offline
  --all
  --require-retention
```

<a name="arguments"></a>

| Argument | Required | Default | Choices | Type |
| --- | --- | --- | --- | --- |
| -h, --help | no | ==SUPPRESS== | — | — |
| --ref | no | refs/heads/guavajam | — | — |
| --base | no |  | — | — |
| --offline | no | False | — | — |
| --all | no | False | — | — |
| --require-retention | no | False | — | — |
