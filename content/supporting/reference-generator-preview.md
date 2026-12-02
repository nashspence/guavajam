---
title: 'Native reference: a-guavajam-static-website-generator preview'
abstract: Preview exactly one committed draft without issuing or claiming a publication. An unsigned preview is always labelled as such, even when the selected commit also happens to be signed. Private assets stay behind the isolated session server.
metadata:
  Component: a-guavajam-static-website-generator
  Basis: Native-generated
---

<a name="metadata"></a>

<a name="context"></a>

Native-generated parser facts for a-guavajam-static-website-generator 0.1.0. Use these declarations in preference to authored invocation examples. The parser reference does not establish every runtime precondition or behavior. See [software versions](reference-distributions.md#versions) and the [manuscript](../manuscript.md) for authored walkthroughs.

<a name="prerequisites"></a>

**Declared operational context.** Use a complete local source repository, exact commit or explicit local ref, pinned Pandoc and a new output directory. Private managed assets need scoped read-only S3 configuration; serving them needs the isolated session server. Preview is not accepted publication.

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
