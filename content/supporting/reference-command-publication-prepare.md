---
title: guavajam publication-prepare
abstract: Qualify an exact content snapshot privately; never sign or authorize delivery.
metadata:
  type: contract element
  component: guavajam
  version: 0.1.0
  basis: generated
---

<a name="metadata"></a>

<a name="usage"></a>

```text
usage: guavajam publication-prepare [-h] --revision REVISION [--require-retention]
```

<a name="arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `--revision` | Exact committed draft revision. | Required | — | — |
| `--require-retention` | Require current, verified Object Lock protection for every asset | Optional | no | — |
