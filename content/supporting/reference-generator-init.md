---
title: 'Native reference: a-guavajam-static-website-generator init'
abstract: Initialize an optional static website index using GuavaJam repository primitives.
metadata:
  Component: a-guavajam-static-website-generator
  Basis: Native-generated
---

<a name="metadata"></a>

<a name="context"></a>

Native-generated parser facts for a-guavajam-static-website-generator 0.1.0. Use these declarations in preference to authored invocation examples. The parser reference does not establish every runtime precondition or behavior. See [software versions](reference-distributions.md#versions) and the [manuscript](../manuscript.md) for authored walkthroughs.

<a name="prerequisites"></a>

**Declared operational context.** Supply a literal external env file with GUAVAJAM_REPO and GUAVAJAM_TOOL_REF (exact reviewed SHA), even for --local. Git needs a commit identity; output must be new. Remote initialization also needs gh authentication, repository creation, Actions and Pages configuration authority. The index starts without publisher trust.

<a name="usage"></a>

```text
usage: a-guavajam-static-website-generator init [-h] --env ENV [--output OUTPUT]
                                                [--local]
                                                {index}
```

<a name="arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `kind` | Initialize a new index repository. | Required | — | `index` |
| `--env` | Explicit configuration environment file. | Required | — | — |
| `--output` | Destination for the new local index repository. | Optional | — | — |
| `--local` | Initialize locally, without GitHub operations. | Optional | no | — |
