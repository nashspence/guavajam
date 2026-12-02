---
title: 'Native reference: a-guavajam-static-website-generator preview-docker'
abstract: Launch the optional static website preview from a publication checkout. Only exact committed author branches are read. Docker runs an independently pinned GuavaJam image with read-only source, optional read-only private S3 access; no source program runs with either credential. No Docker socket is mounted inside the container.
metadata:
  Component: a-guavajam-static-website-generator
  Basis: Native-generated
---

<a name="metadata"></a>

<a name="context"></a>

Native-generated parser facts for a-guavajam-static-website-generator 0.1.0. Use these declarations in preference to authored invocation examples. The parser reference does not establish every runtime precondition or behavior. See [software versions](reference-distributions.md#versions) and the [manuscript](../manuscript.md) for authored walkthroughs.

<a name="prerequisites"></a>

**Declared operational context.** Use Docker and an independently reviewed digest-pinned GUAVAJAM_PREVIEW_IMAGE, a local committed work repository, and a free local port. If the work uses private assets, provide owner-only read-only S3_ENV. Do not mount publisher signing keys or release credentials.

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
