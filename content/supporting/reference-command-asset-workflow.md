---
title: guavajam asset-workflow
abstract: Native command syntax and parser defaults.
---

<a name="scope"></a>

Generated from the native `guavajam asset-workflow` parser. This reference describes syntax; the manuscript explains tasks, trust, outputs and failures.

<a name="usage"></a>

```text
usage: guavajam asset-workflow [-h] {request-gc,request-retire,retire}

Dispatch trusted asset maintenance, or retire an exact branch tip in Actions.

positional arguments:
  {request-gc,request-retire,retire}

options:
  -h, --help            show this help message and exit
```

<a name="arguments"></a>

| Argument | Required | Default | Choices | Type |
| --- | --- | --- | --- | --- |
| -h, --help | no | ==SUPPRESS== | — | — |
| command | yes | — | request-gc, request-retire, retire | — |
