---
title: "guavajam asset-pin"
abstract: "Verify stored bytes and bind their storage identity and optional retention."
metadata:
  Kind: Contract
  Topic: ["Assets","Custody"]
  Component: "guavajam"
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
| `key` | — | Required | — | — |
| `--retain-until` | — | Optional | — | — |
| `--retention-mode` | — | Optional | — | `governance`, `compliance` |
