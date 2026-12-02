---
title: 'Native reference: guavajam asset-workflow'
abstract: Dispatch trusted asset maintenance, or retire an exact branch tip in Actions.
metadata:
  Component: guavajam
  Basis: Native-generated
---

<a name="metadata"></a>

<a name="context"></a>

Native-generated parser facts for guavajam 0.1.0. Use these declarations in preference to authored invocation examples. The parser reference does not establish every runtime precondition or behavior. See [software versions](reference-distributions.md#versions) and the [manuscript](../manuscript.md) for authored walkthroughs.

<a name="prerequisites"></a>

**Declared operational context.** Run inside the work Git repository with an authenticated gh CLI and the trusted administrative workflow. request-gc uses APPLY; request-retire needs BRANCH and HEAD_SHA. The retire operation itself is restricted to trusted Actions context with RETIRE_BRANCH, RETIRE_HEAD_SHA and GUAVAJAM_ASSET_RETIRE_TOKEN. Pause concurrent changes before destructive work.

<a name="usage"></a>

```text
usage: guavajam asset-workflow [-h] {request-gc,request-retire,retire}
```

<a name="arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `command` | Request maintenance or retire an exact reviewed branch in Actions. | Required | — | `request-gc`, `request-retire`, `retire` |
