---
title: 'Native reference: guavajam publication-prepare'
abstract: Qualify an exact content snapshot privately; never sign or authorize delivery.
metadata:
  Component: guavajam
  Basis: Native-generated
---

<a name="metadata"></a>

<a name="context"></a>

Native-generated parser facts for guavajam 0.1.0. Use these declarations in preference to authored invocation examples. The parser reference does not establish every runtime precondition or behavior. See [software versions](reference-distributions.md#versions) and the [manuscript](../manuscript.md) for authored walkthroughs.

<a name="prerequisites"></a>

**Declared operational context.** Run inside the source Git repository. Select a full committed draft SHA. The pinned Pandoc is required; if the draft refers to managed assets, supply private read authority through S3_ENV (owner-only file or documented storage configuration). No storage credentials are needed for text-only source. This operation includes private asset qualification.

<a name="usage"></a>

```text
usage: guavajam publication-prepare [-h] --revision REVISION [--require-retention]
```

<a name="arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `--revision` | Exact committed draft revision. | Required | — | — |
| `--require-retention` | Require current, verified Object Lock protection for every asset | Optional | no | — |
