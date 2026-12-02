---
title: 'Native reference: guavajam catalog-export'
abstract: Export one work's verified first-parent edition history from Git objects.
metadata:
  Component: guavajam
  Basis: Native-generated
---

<a name="metadata"></a>

<a name="context"></a>

Native-generated parser facts for guavajam 0.1.0. Use these declarations in preference to authored invocation examples. The parser reference does not establish every runtime precondition or behavior. See [software versions](reference-distributions.md#versions) and the [manuscript](../manuscript.md) for authored walkthroughs.

<a name="prerequisites"></a>

**Declared operational context.** Use complete SHA-1 Git history and a selected ref or full commit. Git, pinned Pandoc and an independent SSH or GPG verification policy are needed. If the output exists and no previous catalog is supplied, it is the retained checkpoint. Preserve that output independently from the source cache; export does not fetch the remote.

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
