---
title: "guavajam catalog-export"
abstract: "Export the verified edition history and retain a continuity checkpoint."
metadata:
  Kind: Contract
  Topic: ["Publication","Trust"]
  Component: "guavajam"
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
| `--repo` | — | Optional | `.` | — |
| `--ref` | — | Optional | `refs/heads/guavajam` | — |
| `--output` | — | Optional | `.build/guavajam/CATALOG.json` | — |
| `--previous-catalog` | — | Optional | — | — |
| `--trusted-gpg-fingerprint` | — | See alternatives | — | — |
| `--ssh-allowed-signers` | — | See alternatives | — | — |

<a name="alternatives-1"></a>

Choose exactly one of `--trusted-gpg-fingerprint`; `--ssh-allowed-signers`.
