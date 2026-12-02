---
title: 'Native reference: guavajam prepare-asset'
abstract: Prepare original bytes for validated image delivery or an opaque download.
metadata:
  Component: guavajam
  Basis: Native-generated
---

<a name="metadata"></a>

<a name="context"></a>

Native-generated parser facts for guavajam 0.1.0. Use these declarations in preference to authored invocation examples. The parser reference does not establish every runtime precondition or behavior. See [software versions](reference-distributions.md#versions) and the [manuscript](../manuscript.md) for authored walkthroughs.

<a name="prerequisites"></a>

**Declared operational context.** Run inside a work repository with content/asset-policy.json declaring the approved HTTPS origin. Supply a readable original file. This identifies bytes without uploading them or granting public access.

<a name="usage"></a>

```text
usage: guavajam prepare-asset [-h] image
```

<a name="arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `image` | Local source asset file. | Required | — | — |
