---
title: guavajam asset-workflow
abstract: Dispatch trusted asset maintenance, or retire an exact branch tip in Actions.
metadata:
  Kind: Contract
  Topic:
  - Assets
  - Custody
  Component: guavajam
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
