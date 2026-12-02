---
title: 'Native reference: guavajam asset-pin'
abstract: Hash and pin stored objects, using versions and retention only when available.
metadata:
  Component: guavajam
  Basis: Native-generated
---

<a name="metadata"></a>

<a name="context"></a>

Native-generated parser facts for guavajam 0.1.0. Use these declarations in preference to authored invocation examples. The parser reference does not establish every runtime precondition or behavior. See [software versions](reference-distributions.md#versions) and the [manuscript](../manuscript.md) for authored walkthroughs.

<a name="prerequisites"></a>

**Declared operational context.** Run inside the work Git repository with scoped storage pin credentials, a stored digest key and its exact bytes. An explicit future retention time and mode are needed together for Object Lock; storage capabilities and immutable version must support that commitment. This is not release authority.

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
