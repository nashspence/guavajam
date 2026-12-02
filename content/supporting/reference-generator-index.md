---
title: 'Native reference: a-guavajam-static-website-generator index'
abstract: 'Optional collection view: a public repository directory plus independent trust.'
metadata:
  Component: a-guavajam-static-website-generator
  Basis: Native-generated
---

<a name="metadata"></a>

<a name="context"></a>

Native-generated parser facts for a-guavajam-static-website-generator 0.1.0. Use these declarations in preference to authored invocation examples. The parser reference does not establish every runtime precondition or behavior. See [software versions](reference-distributions.md#versions) and the [manuscript](../manuscript.md) for authored walkthroughs.

<a name="prerequisites"></a>

**Declared operational context.** Use Git, pinned Pandoc, a public HTTPS index URL or local YAML file listing repositories, and an independently supplied trust YAML with external keys. Verify every selected public dependency. The managed output retains state; Pages mode requires both previous-state and state-output, and those arguments are invalid outside Pages mode.

<a name="usage"></a>

```text
usage: a-guavajam-static-website-generator index [-h] --index INDEX
                                                 [--site-origin SITE_ORIGIN] --trust
                                                 TRUST --output OUTPUT [--pages]
                                                 [--previous-state PREVIOUS_STATE]
                                                 [--state-output STATE_OUTPUT]
```

<a name="arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `--index` | Public index URL or local YAML index. | Required | — | — |
| `--site-origin` | Optional deployed HTTP(S) origin for link classification | Optional | — | — |
| `--trust` | External per-repository trust policy file. | Required | — | — |
| `--output` | Destination for the verified collection view. | Required | — | — |
| `--pages` | Build a static GitHub Pages artifact | Optional | no | — |
| `--previous-state` | Previously retained Pages checkpoint. | Optional | — | — |
| `--state-output` | Destination for the verified next Pages checkpoint. | Optional | — | — |
