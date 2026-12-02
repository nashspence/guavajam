---
title: 'Native reference: guavajam assets-qualify'
abstract: Qualify one exact committed draft using private storage, without release authority.
metadata:
  Component: guavajam
  Basis: Native-generated
---

<a name="metadata"></a>

<a name="context"></a>

Native-generated parser facts for guavajam 0.1.0. Use these declarations in preference to authored invocation examples. The parser reference does not establish every runtime precondition or behavior. See [software versions](reference-distributions.md#versions) and the [manuscript](../manuscript.md) for authored walkthroughs.

<a name="prerequisites"></a>

**Declared operational context.** Select a source repository and a full committed draft SHA. The pinned Pandoc is required. Managed references require an approved asset origin and private read authority (S3_ENV or documented storage configuration). No credentials are needed for text-only source. Does not authorize public delivery.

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
