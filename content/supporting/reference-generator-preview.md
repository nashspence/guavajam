---
title: a-guavajam-static-website-generator preview
abstract: Preview exactly one committed draft without issuing or claiming a publication. An unsigned preview is always labelled as such, even when the selected commit also happens to be signed. Private assets stay behind the isolated session server.
metadata:
  type: contract element
  component: a-guavajam-static-website-generator
  version: 0.1.0
  basis: generated
---

<a name="metadata"></a>

<a name="usage"></a>

```text
usage: a-guavajam-static-website-generator preview [-h] --repo REPO
                                                   [--site-origin SITE_ORIGIN] --ref REF
                                                   --output OUTPUT [--serve]
                                                   [--port PORT] [--require-retention]
```

<a name="arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `--repo` | Path to the source Git repository. | Required | — | — |
| `--site-origin` | Optional deployed HTTP(S) origin for link classification | Optional | — | — |
| `--ref` | full commit or explicit local branch ref | Required | — | — |
| `--output` | New destination for the explicitly unsigned preview. | Required | — | — |
| `--serve` | Serve the preview in an isolated local session. | Optional | no | — |
| `--port` | Local preview port; zero chooses a free port. | Optional | `0` | — |
| `--require-retention` | Require current verified Object Lock protection for every asset. | Optional | no | — |
