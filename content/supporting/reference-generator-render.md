---
title: 'Native reference: a-guavajam-static-website-generator render'
abstract: Render a pinned GuavaJam-convention Git tree as a disposable, script-free view. No GitHub API, source-program execution, B2 credentials, runtime JavaScript, or release identity is required. Callers explicitly supply an independently trusted revision/signature policy, or request an unmistakable draft preview.
metadata:
  Component: a-guavajam-static-website-generator
  Basis: Native-generated
---

<a name="metadata"></a>

<a name="context"></a>

Native-generated parser facts for a-guavajam-static-website-generator 0.1.0. Use these declarations in preference to authored invocation examples. The parser reference does not establish every runtime precondition or behavior. See [software versions](reference-distributions.md#versions) and the [manuscript](../manuscript.md) for authored walkthroughs.

<a name="prerequisites"></a>

**Declared operational context.** Use a complete source Git repository with the exact full commit and the pinned Pandoc toolchain. Supply external SSH or GPG trust for verified rendering; unsigned preview is explicitly provisional. The output directory must be new. Verified rendering checks source and signatures without verifying public asset delivery; readers need access to referenced assets. Use site for a work history and index for a collection.

<a name="usage"></a>

```text
usage: a-guavajam-static-website-generator render [-h] --repo REPO --revision REVISION
                                                  --output OUTPUT
                                                  [--site-origin SITE_ORIGIN]
                                                  (--trusted-gpg-fingerprint TRUSTED_GPG_FINGERPRINT | --ssh-allowed-signers SSH_ALLOWED_SIGNERS | --unsigned-preview)
```

<a name="arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `--repo` | Path to the source Git repository. | Required | — | — |
| `--revision` | Full exact commit to render. | Required | — | — |
| `--output` | New destination for the edition view. | Required | — | — |
| `--site-origin` | Optional deployed HTTP(S) origin for link classification | Optional | — | — |
| `--trusted-gpg-fingerprint` | Externally trusted GPG fingerprint; repeat for multiple trusted signers. | See alternatives; repeatable | — | — |
| `--ssh-allowed-signers` | External SSH allowed-signers policy file. | See alternatives | — | — |
| `--unsigned-preview` | Render explicitly unverified draft source, never public publication. | See alternatives | no | — |

<a name="alternatives-1"></a>

Choose exactly one of `--trusted-gpg-fingerprint`; `--ssh-allowed-signers`; `--unsigned-preview`.
