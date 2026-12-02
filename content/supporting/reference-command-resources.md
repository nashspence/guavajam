---
title: 'Native reference: guavajam resources'
abstract: Export optional installed resources without a Git or view dependency.
metadata:
  Component: guavajam
  Basis: Native-generated
---

<a name="metadata"></a>

<a name="context"></a>

Native-generated parser facts for guavajam 0.1.0. Use these declarations in preference to authored invocation examples. The parser reference does not establish every runtime precondition or behavior. See [software versions](reference-distributions.md#versions) and the [manuscript](../manuscript.md) for authored walkthroughs.

<a name="prerequisites"></a>

**Declared operational context.** Run with the installed package; no work repository or provider is required. The destination must not exist. Exported credential templates contain placeholders, not credentials.

<a name="usage"></a>

```text
usage: guavajam resources [-h] --output OUTPUT {credentials,preview}
```

<a name="arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `name` | Name of an installed optional resource. | Required | — | `credentials`, `preview` |
| `--output` | New destination path for the resource. | Required | — | — |
