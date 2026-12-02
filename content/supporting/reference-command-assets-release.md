---
title: guavajam assets-release
abstract: Plan or authorize public delivery of the exact reviewed edition.
metadata:
  Kind: Contract
  Topic:
  - Assets
  - Publication
  - Custody
  Component: guavajam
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
| `--repo` | Path to the source Git repository. | Optional | `.` | — |
| `--revision` | exact signed publication commit | Required | — | — |
| `--expected-tip` | exact reviewed remote publication tip | Required | — | — |
| `--remote` | Remote whose publication tip is independently checked. | Optional | `origin` | — |
| `--release-env` | owner-only S3 configuration for the separate release-prefix authority | Required | — | — |
| `--apply` | authorize public disclosure; default verifies without writes | Optional | no | — |
| `--require-retention` | Require current verified Object Lock protection for every asset. | Optional | no | — |
| `--trusted-gpg-fingerprint` | Externally trusted GPG fingerprint; repeat for multiple trusted signers. | See alternatives; repeatable | — | — |
| `--ssh-allowed-signers` | External SSH allowed-signers policy file. | See alternatives | — | — |

<a name="alternatives-1"></a>

Choose exactly one of `--trusted-gpg-fingerprint`; `--ssh-allowed-signers`.
