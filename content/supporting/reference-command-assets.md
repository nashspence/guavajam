---
title: guavajam assets
abstract: Native command syntax and parser defaults.
---

<a name="scope"></a>

Generated from the native `guavajam assets` parser. This reference describes syntax; the manuscript explains tasks, trust, outputs and failures.

<a name="usage"></a>

```text
usage: guavajam assets [-h] {upload,gc} ...

Upload original images or conservatively collect abandoned asset objects.

positional arguments:
  {upload,gc}

options:
  -h, --help   show this help message and exit
```

<a name="arguments"></a>

| Argument | Required | Default | Choices | Type |
| --- | --- | --- | --- | --- |
| -h, --help | no | ==SUPPRESS== | — | — |

<a name="command-upload-section"></a>

## Subcommand: upload

<a name="upload-usage"></a>

```text
usage: guavajam assets upload [-h] image

positional arguments:
  image

options:
  -h, --help  show this help message and exit
```

<a name="upload-arguments"></a>

| Argument | Required | Default | Choices | Type |
| --- | --- | --- | --- | --- |
| -h, --help | no | ==SUPPRESS== | — | — |
| image | yes | — | — | Path |

<a name="command-gc-section"></a>

## Subcommand: gc

<a name="gc-usage"></a>

```text
usage: guavajam assets gc [-h] [--apply]

options:
  -h, --help  show this help message and exit
  --apply
```

<a name="gc-arguments"></a>

| Argument | Required | Default | Choices | Type |
| --- | --- | --- | --- | --- |
| -h, --help | no | ==SUPPRESS== | — | — |
| --apply | no | False | — | — |
