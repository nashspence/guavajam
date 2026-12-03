---
title: a-guavajam-static-website-generator site
abstract: Derive a script-free edition directory from one independently verified work.
metadata:
  type: contract element
  component: a-guavajam-static-website-generator
  version: 0.1.0
  basis: generated
---

<a name="metadata"></a>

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
