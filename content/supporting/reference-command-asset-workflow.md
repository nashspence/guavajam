---
title: guavajam asset-workflow
abstract: Dispatch trusted asset maintenance, or retire an exact branch tip in Actions.
metadata:
  type: contract element
  component: guavajam
  version: 0.1.0
  basis: generated
---

<a name="metadata"></a>

<a name="usage"></a>

```text
usage: guavajam asset-workflow [-h] {request-gc,request-retire,retire}
```

<a name="arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `command` | Request maintenance or retire an exact reviewed branch in Actions. | Required | — | `request-gc`, `request-retire`, `retire` |
