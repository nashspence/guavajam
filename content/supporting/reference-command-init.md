---
title: guavajam init
abstract: Native command syntax and parser defaults.
---

<a name="scope"></a>

Generated from the native `guavajam init` parser. This reference describes syntax; the manuscript explains tasks, trust, outputs and failures.

<a name="usage"></a>

```text
usage: guavajam init [-h] --env ENV [--output OUTPUT] [--local] [--attach ATTACH] {work}

One-time GitHub repository bootstrap; never part of ordinary authoring or publication.

positional arguments:
  {work}

options:
  -h, --help       show this help message and exit
  --env ENV
  --output OUTPUT
  --local          Initialize locally, without GitHub operations
  --attach ATTACH  Existing software repository; create a local orphan worktree
```

<a name="arguments"></a>

| Argument | Required | Default | Choices | Type |
| --- | --- | --- | --- | --- |
| -h, --help | no | ==SUPPRESS== | — | — |
| kind | yes | — | work | — |
| --env | yes | — | — | Path |
| --output | no | — | — | Path |
| --local | no | False | — | — |
| --attach | no | — | — | Path |
