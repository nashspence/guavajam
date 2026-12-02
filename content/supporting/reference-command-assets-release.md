---
title: 'Native reference: guavajam assets-release'
abstract: Plan or authorize public delivery of the exact reviewed edition.
metadata:
  Component: guavajam
  Basis: Native-generated
---

<a name="metadata"></a>

<a name="context"></a>

Native-generated parser facts for guavajam 0.1.0. Use these declarations in preference to authored invocation examples. The parser reference does not establish every runtime precondition or behavior. See [software versions](reference-distributions.md#versions) and the [manuscript](../manuscript.md) for authored walkthroughs.

<a name="prerequisites"></a>

**Declared operational context.** Use a complete source Git repository, an independently trusted signed accepted edition and the exact reviewed remote publication tip. Provide private read configuration and the distinct owner-only release configuration; both must identify the intended private store and released mappings. Plan first. Applying authorizes irreversible disclosure, not a reversible preview.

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
