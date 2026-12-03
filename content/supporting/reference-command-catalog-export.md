---
title: guavajam catalog-export
abstract: Export one work's verified first-parent edition history from Git objects.
metadata:
  type: contract element
  component: guavajam
  version: 0.1.0
  basis: generated
---

<a name="metadata"></a>

<a name="usage"></a>

```text
usage: guavajam catalog-export [-h] [--repo REPO] [--ref REF] [--output OUTPUT]
                               [--previous-catalog PREVIOUS_CATALOG]
                               (--trusted-gpg-fingerprint TRUSTED_GPG_FINGERPRINT | --ssh-allowed-signers SSH_ALLOWED_SIGNERS)
```

<a name="arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `--repo` | Path to the source Git repository. | Optional | `.` | — |
| `--ref` | Publication history ref to inspect. | Optional | `refs/heads/guavajam` | — |
| `--output` | Destination for the verified catalog. | Optional | `.build/guavajam/CATALOG.json` | — |
| `--previous-catalog` | Previously retained catalog for continuity checks. | Optional | — | — |
| `--trusted-gpg-fingerprint` | Externally trusted GPG fingerprint; repeat for multiple trusted signers. | See alternatives; repeatable | — | — |
| `--ssh-allowed-signers` | External SSH allowed-signers policy file. | See alternatives | — | — |

<a name="alternatives-1"></a>

Choose exactly one of `--trusted-gpg-fingerprint`; `--ssh-allowed-signers`.
