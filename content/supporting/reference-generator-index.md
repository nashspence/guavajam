---
title: a-guavajam-static-website-generator index
abstract: 'Optional collection view: a public repository directory plus independent trust.'
metadata:
  type: contract element
  component: a-guavajam-static-website-generator
  version: 0.1.0
  basis: generated
---

<a name="metadata"></a>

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
