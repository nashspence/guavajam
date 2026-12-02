---
title: "guavajam publication-check"
abstract: "Verify an exact signed source revision and construct document or passage citations."
metadata:
  Kind: Contract
  Topic: ["Publication","Trust"]
  Component: "guavajam"
---

<a name="metadata"></a>

<a name="usage"></a>

```text
usage: guavajam publication-check [-h] [--repo REPO] --revision REVISION
                                  (--trusted-gpg-fingerprint FINGERPRINTS | --ssh-allowed-signers SSH_ALLOWED_SIGNERS)
                                  [--offline] [--anchor ANCHOR] [--document DOCUMENT]
```

<a name="arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `--repo` | — | Optional | `.` | — |
| `--revision` | full Git commit SHA-1, never branch or tag | Required | — | — |
| `--trusted-gpg-fingerprint` | — | See alternatives | — | — |
| `--ssh-allowed-signers` | — | See alternatives | — | — |
| `--offline` | inspect signature and source only; cannot qualify publication assets | Optional | no | — |
| `--anchor` | — | Optional | — | — |
| `--document` | full reviewed supporting-document path in the published work | Optional | — | — |

<a name="alternatives-1"></a>

Choose exactly one of `--trusted-gpg-fingerprint`; `--ssh-allowed-signers`.
