---
title: guavajam publication-prepare
abstract: Native command syntax and parser defaults.
---

<a name="scope"></a>

Generated from the native `guavajam publication-prepare` parser. This reference describes syntax; the manuscript explains tasks, trust, outputs and failures.

<a name="usage"></a>

```text
usage: guavajam publication-prepare [-h] --revision REVISION [--require-retention]

Qualify an exact content snapshot privately; never sign or authorize delivery.

options:
  -h, --help           show this help message and exit
  --revision REVISION
  --require-retention  Require current, verified Object Lock protection for every asset
```

<a name="arguments"></a>

| Argument | Required | Default | Choices | Type |
| --- | --- | --- | --- | --- |
| -h, --help | no | ==SUPPRESS== | — | — |
| --revision | yes | — | — | — |
| --require-retention | no | False | — | — |
