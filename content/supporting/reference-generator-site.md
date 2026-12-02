---
title: 'Native reference: a-guavajam-static-website-generator site'
abstract: Derive a script-free edition directory from one independently verified work.
metadata:
  Component: a-guavajam-static-website-generator
  Basis: Native-generated
---

<a name="metadata"></a>

<a name="context"></a>

Native-generated parser facts for a-guavajam-static-website-generator 0.1.0. Use these declarations in preference to authored invocation examples. The parser reference does not establish every runtime precondition or behavior. See [software versions](reference-distributions.md#versions) and the [manuscript](../manuscript.md) for authored walkthroughs.

<a name="prerequisites"></a>

**Declared operational context.** Use a complete source Git repository and an explicit independently trusted publication history. Supply Git, pinned Pandoc and external signer policy. The build verifies source history; public asset delivery is checked separately. Output is a new directory; use a separately retained catalog to establish continuity.

<a name="usage"></a>

```text
usage: a-guavajam-static-website-generator site [-h] --repo REPO [--ref REF] --output
                                                OUTPUT [--site-origin SITE_ORIGIN]
                                                [--previous-catalog PREVIOUS_CATALOG]
                                                (--trusted-gpg-fingerprint TRUSTED_GPG_FINGERPRINT | --ssh-allowed-signers SSH_ALLOWED_SIGNERS)
```

<a name="arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `--repo` | Path to the source Git repository. | Required | — | — |
| `--ref` | Publication history ref to inspect. | Optional | `refs/heads/guavajam` | — |
| `--output` | New destination for the verified site. | Required | — | — |
| `--site-origin` | Optional deployed HTTP(S) origin for link classification | Optional | — | — |
| `--previous-catalog` | Previously retained catalog for continuity checks. | Optional | — | — |
| `--trusted-gpg-fingerprint` | Externally trusted GPG fingerprint; repeat for multiple trusted signers. | See alternatives; repeatable | — | — |
| `--ssh-allowed-signers` | External SSH allowed-signers policy file. | See alternatives | — | — |

<a name="alternatives-1"></a>

Choose exactly one of `--trusted-gpg-fingerprint`; `--ssh-allowed-signers`.
