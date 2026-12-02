---
title: "guavajam archive"
abstract: "Export or independently verify a complete exact source archive."
metadata:
  Kind: Contract
  Topic: ["Preservation","Trust"]
  Component: "guavajam"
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
| `operation` | — | Required | — | `export`, `check` |
| `--revision` | — | Required | — | — |
| `--directory` | — | Required | — | — |
| `--trusted-gpg-fingerprint` | — | See alternatives | — | — |
| `--ssh-allowed-signers` | — | See alternatives | — | — |

<a name="alternatives-1"></a>

Choose exactly one of `--trusted-gpg-fingerprint`; `--ssh-allowed-signers`.
