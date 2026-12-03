---
title: guavajam asset-pin
abstract: Hash and pin stored objects, using versions and retention only when available.
metadata:
  type: contract element
  component: guavajam
  version: 0.1.0
  basis: generated
---

<a name="metadata"></a>

<a name="usage"></a>

```text
usage: guavajam asset-pin [-h] [--retain-until RETAIN_UNTIL]
                          [--retention-mode {governance,compliance}]
                          key
```

<a name="arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `key` | Canonical content-addressed asset key. | Required | — | — |
| `--retain-until` | Requested retention expiry as a Unix timestamp in milliseconds. | Optional | — | — |
| `--retention-mode` | Object Lock retention mode. | Optional | — | `governance`, `compliance` |
