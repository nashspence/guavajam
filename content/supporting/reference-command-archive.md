---
title: 'Native reference: guavajam archive'
abstract: Preserve signed source Git objects and deduplicated assets; verify against external trust.
metadata:
  Component: guavajam
  Basis: Native-generated
---

<a name="metadata"></a>

<a name="context"></a>

Native-generated parser facts for guavajam 0.1.0. Use these declarations in preference to authored invocation examples. The parser reference does not establish every runtime precondition or behavior. See [software versions](reference-distributions.md#versions) and the [manuscript](../manuscript.md) for authored walkthroughs.

<a name="prerequisites"></a>

**Declared operational context.** Export from the source Git repository containing the exact signed commit; check can run outside that repository. Both require Git, pinned Pandoc, external signer trust and the exact expected revision. Export uses public managed dependencies when present and a new external directory. Check uses the saved bundle and objects, not the original service.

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
