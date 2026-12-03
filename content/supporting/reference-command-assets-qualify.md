---
title: guavajam assets-qualify
abstract: Qualify one exact committed draft using private storage, without release authority.
metadata:
  Component: guavajam
  Version: 0.1.0
  Basis: Generated
---

<a name="metadata"></a>

<a name="usage"></a>

```text
usage: guavajam assets-qualify [-h] [--repo REPO] --revision REVISION
                               [--require-retention]
```

<a name="arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `--repo` | Path to the source Git repository. | Optional | `.` | — |
| `--revision` | Exact committed draft to qualify. | Required | — | — |
| `--require-retention` | Require current verified Object Lock protection for every asset. | Optional | no | — |
