---
title: a-guavajam-static-website-generator preview-docker
abstract: Launch the optional static website preview from a publication checkout. Only exact committed author branches are read. Docker runs an independently pinned GuavaJam image with read-only source, optional read-only private S3 access; no source program runs with either credential. No Docker socket is mounted inside the container.
metadata:
  type: contract element
  component: a-guavajam-static-website-generator
  version: 0.1.0
  basis: generated
---

<a name="metadata"></a>

<a name="usage"></a>

```text
usage: a-guavajam-static-website-generator preview-docker [-h] [--repo REPO]
                                                          [--site-origin SITE_ORIGIN]
                                                          [--port PORT]
```

<a name="arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `--repo` | Path to the source Git repository. | Optional | `.` | — |
| `--site-origin` | Optional deployed HTTP(S) origin for link classification | Optional | — | — |
| `--port` | Local preview service port. | Optional | `8082` | — |
