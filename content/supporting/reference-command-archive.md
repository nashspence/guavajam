---
title: guavajam archive
abstract: Preserve signed source Git objects and deduplicated assets; verify against external trust.
metadata:
  type: contract element
  component: guavajam
  version: 0.1.0
  basis: generated
---

<a name="metadata"></a>

<a name="usage"></a>

```text
usage: guavajam archive [-h] --revision REVISION --directory DIRECTORY
                        (--trusted-gpg-fingerprint TRUSTED_GPG_FINGERPRINT | --ssh-allowed-signers SSH_ALLOWED_SIGNERS)
                        {export,check}
```

<a name="arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `operation` | Export a new archive or verify an existing archive against external trust. | Required | — | `export`, `check` |
| `--revision` | Exact signed publication commit. | Required | — | — |
| `--directory` | New external archive directory for export, or existing archive directory for check. | Required | — | — |
| `--trusted-gpg-fingerprint` | Externally trusted GPG fingerprint; repeat for multiple trusted signers. | See alternatives; repeatable | — | — |
| `--ssh-allowed-signers` | External SSH allowed-signers policy file. | See alternatives | — | — |

<a name="alternatives-1"></a>

Choose exactly one of `--trusted-gpg-fingerprint`; `--ssh-allowed-signers`.
