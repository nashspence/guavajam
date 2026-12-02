---
title: guavajam assets-release
abstract: Native command syntax and parser defaults.
---

<a name="scope"></a>

Generated from the native `guavajam assets-release` parser. This reference describes syntax; the manuscript explains tasks, trust, outputs and failures.

<a name="usage"></a>

```text
usage: guavajam assets-release [-h] [--repo REPO] --revision REVISION --expected-tip
                               EXPECTED_TIP [--remote REMOTE] --release-env RELEASE_ENV
                               [--apply] [--require-retention]
                               (--trusted-gpg-fingerprint TRUSTED_GPG_FINGERPRINT | --ssh-allowed-signers SSH_ALLOWED_SIGNERS)

Release verified assets only for an externally trusted edition on remote publication
tip. Private pins do not authorize delivery. Public eligibility and object identity are
monotonic; retention may only extend. Records are written by a separately privileged
operator, never a PR job or the optional view. Missing records deny delivery. Multiple
object writes are intentionally not a distributed transaction: retry reconciles exact
records and public delivery without signing another edition.

options:
  -h, --help            show this help message and exit
  --repo REPO
  --revision REVISION   exact signed publication commit
  --expected-tip EXPECTED_TIP
                        exact reviewed remote publication tip
  --remote REMOTE
  --release-env RELEASE_ENV
                        owner-only S3 configuration for the separate release-prefix
                        authority
  --apply               authorize public disclosure; default verifies without writes
  --require-retention
  --trusted-gpg-fingerprint TRUSTED_GPG_FINGERPRINT
  --ssh-allowed-signers SSH_ALLOWED_SIGNERS
```

<a name="arguments"></a>

| Argument | Required | Default | Choices | Type |
| --- | --- | --- | --- | --- |
| -h, --help | no | ==SUPPRESS== | — | — |
| --repo | no | . | — | Path |
| --revision | yes | — | — | — |
| --expected-tip | yes | — | — | — |
| --remote | no | origin | — | — |
| --release-env | yes | — | — | Path |
| --apply | no | False | — | — |
| --require-retention | no | False | — | — |
| --trusted-gpg-fingerprint | no | [] | — | — |
| --ssh-allowed-signers | no | — | — | Path |
