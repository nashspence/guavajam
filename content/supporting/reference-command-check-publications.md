---
title: 'Native reference: guavajam check-publications'
abstract: Audit accepted content changes using repository-external publisher trust.
metadata:
  Component: guavajam
  Basis: Native-generated
---

<a name="metadata"></a>

<a name="context"></a>

Native-generated parser facts for guavajam 0.1.0. Use these declarations in preference to authored invocation examples. The parser reference does not establish every runtime precondition or behavior. See [software versions](reference-distributions.md#versions) and the [manuscript](../manuscript.md) for authored walkthroughs.

<a name="prerequisites"></a>

**Declared operational context.** Run inside a complete source Git repository. For content changes, provide exactly one external signer policy: GUAVAJAM_PUBLISHER_SSH_SIGNERS text, or GUAVAJAM_PUBLISHER_GPG_FINGERPRINTS and GUAVAJAM_PUBLISHER_GPG_PUBLIC_KEYS. Git, pinned Pandoc and the corresponding verifier are needed; online checks also require reachable public assets. Retention checking requires online mode.

<a name="usage"></a>

```text
usage: guavajam check-publications [-h] [--ref REF] [--base BASE] [--offline] [--all]
                                   [--require-retention]
```

<a name="arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `--ref` | Publication history ref to inspect. | Optional | `refs/heads/guavajam` | — |
| `--base` | Exact previous accepted tip; may be supplied by GUAVAJAM_BASE_SHA. | Optional | `` | — |
| `--offline` | Verify source and signatures without public asset requests. | Optional | no | — |
| `--all` | Inspect the complete selected history. | Optional | no | — |
| `--require-retention` | Require current verified Object Lock protection for every asset. | Optional | no | — |
