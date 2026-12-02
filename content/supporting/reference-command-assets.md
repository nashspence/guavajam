---
title: 'Native reference: guavajam assets'
abstract: Upload original images or conservatively collect abandoned asset objects.
metadata:
  Component: guavajam
  Basis: Native-generated
---

<a name="metadata"></a>

<a name="context"></a>

Native-generated parser facts for guavajam 0.1.0. Use these declarations in preference to authored invocation examples. The parser reference does not establish every runtime precondition or behavior. See [software versions](reference-distributions.md#versions) and the [manuscript](../manuscript.md) for authored walkthroughs.

<a name="prerequisites"></a>

**Declared operational context.** Run inside the work Git repository. Upload uses an approved source asset origin, readable input and scoped private storage credentials. Collection additionally requires complete history, a stable remote branch/PR inventory and independently retained roots/leases. Apply only through the trusted maintenance workflow with concurrent mutations paused.

<a name="usage"></a>

```text
usage: guavajam assets [-h] {upload,gc} ...
```

<a name="upload-section"></a>

## upload

<a name="upload-purpose"></a>

Verify and stage an original asset privately.

<a name="upload-usage"></a>

```text
usage: guavajam assets upload [-h] image
```

<a name="upload-arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `image` | Local original asset file. | Required | — | — |

<a name="gc-section"></a>

## gc

<a name="gc-purpose"></a>

Conservatively identify and collect eligible abandoned assets.

<a name="gc-usage"></a>

```text
usage: guavajam assets gc [-h] [--apply]
```

<a name="gc-arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `--apply` | Collect verified eligible objects; otherwise report a plan. | Optional | no | — |
