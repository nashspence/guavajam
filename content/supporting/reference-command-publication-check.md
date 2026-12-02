---
title: 'Native reference: guavajam publication-check'
abstract: Verify an exact publication commit, source and declared citation anchor.
metadata:
  Component: guavajam
  Basis: Native-generated
---

<a name="metadata"></a>

<a name="context"></a>

Native-generated parser facts for guavajam 0.1.0. Use these declarations in preference to authored invocation examples. The parser reference does not establish every runtime precondition or behavior. See [software versions](reference-distributions.md#versions) and the [manuscript](../manuscript.md) for authored walkthroughs.

<a name="prerequisites"></a>

**Declared operational context.** Use a repository containing the full selected commit, Git and pinned Pandoc. Supply independently retained SSH allowed signers outside the repository or GPG fingerprints with verification keys available. Online mode also needs anonymous access to managed dependencies; offline mode does not establish public delivery. A valid exact source check alone does not establish acceptance on a selected history.

<a name="usage"></a>

```text
usage: guavajam publication-check [-h] [--repo REPO] --revision REVISION
                                  (--trusted-gpg-fingerprint FINGERPRINTS | --ssh-allowed-signers SSH_ALLOWED_SIGNERS)
                                  [--offline] [--anchor ANCHOR] [--document DOCUMENT]
```

<a name="arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `--repo` | Path to the source Git repository. | Optional | `.` | — |
| `--revision` | full Git commit SHA-1, never branch or tag | Required | — | — |
| `--trusted-gpg-fingerprint` | Externally trusted GPG fingerprint; repeat for multiple trusted signers. | See alternatives; repeatable | — | — |
| `--ssh-allowed-signers` | External SSH allowed-signers policy file. | See alternatives | — | — |
| `--offline` | inspect signature and source only; cannot qualify publication assets | Optional | no | — |
| `--anchor` | Declared stable passage anchor in the selected document. | Optional | — | — |
| `--document` | full reviewed supporting-document path in the published work | Optional | — | — |

<a name="alternatives-1"></a>

Choose exactly one of `--trusted-gpg-fingerprint`; `--ssh-allowed-signers`.
