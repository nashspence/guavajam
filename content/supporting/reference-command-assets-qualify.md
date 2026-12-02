---
title: guavajam assets-qualify
abstract: Native command syntax and parser defaults.
---

<a name="scope"></a>

Generated from the native `guavajam assets-qualify` parser. This reference describes syntax; the manuscript explains tasks, trust, outputs and failures.

<a name="usage"></a>

```text
usage: guavajam assets-qualify [-h] [--repo REPO] --revision REVISION
                               [--require-retention]

Qualify one exact committed draft using private storage, without release authority.

options:
  -h, --help           show this help message and exit
  --repo REPO
  --revision REVISION
  --require-retention
```

<a name="arguments"></a>

| Argument | Required | Default | Choices | Type |
| --- | --- | --- | --- | --- |
| -h, --help | no | ==SUPPRESS== | — | — |
| --repo | no | . | — | Path |
| --revision | yes | — | — | — |
| --require-retention | no | False | — | — |
