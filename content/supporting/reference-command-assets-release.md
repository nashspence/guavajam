---
title: "guavajam assets-release"
abstract: "Plan or explicitly authorize public delivery for an accepted edition at an exact remote tip."
metadata:
  Kind: Contract
  Topic: ["Assets","Publication","Custody"]
  Component: "guavajam"
---

<a name="metadata"></a>

<a name="usage"></a>

```text
usage: guavajam assets-release [-h] [--repo REPO] --revision REVISION --expected-tip
                               EXPECTED_TIP [--remote REMOTE] --release-env RELEASE_ENV
                               [--apply] [--require-retention]
                               (--trusted-gpg-fingerprint TRUSTED_GPG_FINGERPRINT | --ssh-allowed-signers SSH_ALLOWED_SIGNERS)
```

<a name="arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `--repo` | — | Optional | `.` | — |
| `--revision` | exact signed publication commit | Required | — | — |
| `--expected-tip` | exact reviewed remote publication tip | Required | — | — |
| `--remote` | — | Optional | `origin` | — |
| `--release-env` | owner-only S3 configuration for the separate release-prefix authority | Required | — | — |
| `--apply` | authorize public disclosure; default verifies without writes | Optional | no | — |
| `--require-retention` | — | Optional | no | — |
| `--trusted-gpg-fingerprint` | — | See alternatives | — | — |
| `--ssh-allowed-signers` | — | See alternatives | — | — |

<a name="alternatives-1"></a>

Choose exactly one of `--trusted-gpg-fingerprint`; `--ssh-allowed-signers`.
