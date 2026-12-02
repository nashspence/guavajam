---
title: 'Native reference: guavajam asset-policy'
abstract: Plan or install the branch-deletion-only ruleset for a dedicated maintenance App.
metadata:
  Component: guavajam
  Basis: Native-generated
---

<a name="metadata"></a>

<a name="context"></a>

Native-generated parser facts for guavajam 0.1.0. Use these declarations in preference to authored invocation examples. The parser reference does not establish every runtime precondition or behavior. See [software versions](reference-distributions.md#versions) and the [manuscript](../manuscript.md) for authored walkthroughs.

<a name="prerequisites"></a>

**Declared operational context.** Run inside a GitHub work repository with authenticated gh administrative permissions and ASSET_APP set to the dedicated maintenance App slug. Independent active no-bypass protections and disabled automatic branch deletion are prerequisites; planning does not bypass those checks.

<a name="usage"></a>

```text
usage: guavajam asset-policy [-h] [--apply]
```

<a name="arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `--apply` | Apply the reviewed maintenance policy; otherwise only plan. | Optional | no | — |
