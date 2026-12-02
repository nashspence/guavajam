---
title: guavajam asset-pin
abstract: Native command syntax and parser defaults.
---

<a name="scope"></a>

Generated from the native `guavajam asset-pin` parser. This reference describes syntax; the manuscript explains tasks, trust, outputs and failures.

<a name="usage"></a>

```text
usage: guavajam asset-pin [-h] [--retain-until RETAIN_UNTIL]
                          [--retention-mode {governance,compliance}]
                          key

Hash and pin stored objects, using versions and retention only when available.

positional arguments:
  key

options:
  -h, --help            show this help message and exit
  --retain-until RETAIN_UNTIL
  --retention-mode {governance,compliance}
```

<a name="arguments"></a>

| Argument | Required | Default | Choices | Type |
| --- | --- | --- | --- | --- |
| -h, --help | no | ==SUPPRESS== | — | — |
| key | yes | — | — | — |
| --retain-until | no | — | — | int |
| --retention-mode | no | — | governance, compliance | — |
