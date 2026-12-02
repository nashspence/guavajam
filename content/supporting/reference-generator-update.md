---
title: 'Native reference: a-guavajam-static-website-generator update'
abstract: 'One periodic update: fetch, verify, derive, reuse views, atomically switch site. No scheduler is installed. No source checkout, publication, DOI record or remote branch is changed. Only an operator-selected local fetch ref is updated. Serve OUTPUT/current; never serve the private cache or generation parent.'
metadata:
  Component: a-guavajam-static-website-generator
  Basis: Native-generated
---

<a name="metadata"></a>

<a name="context"></a>

Native-generated parser facts for a-guavajam-static-website-generator 0.1.0. Use these declarations in preference to authored invocation examples. The parser reference does not establish every runtime precondition or behavior. See [software versions](reference-distributions.md#versions) and the [manuscript](../manuscript.md) for authored walkthroughs.

<a name="prerequisites"></a>

**Declared operational context.** Use a complete local source repository with a configured remote/ref unless --no-fetch selects an independently refreshed local history. Supply Git, pinned Pandoc, independent publisher trust and reachable public dependencies. If no explicit trust flags, use TRUSTED_GPG_FINGERPRINT or SSH_ALLOWED_SIGNERS (default external file ~/.config/guavajam/allowed_signers). The output is a managed root; serve only current, not private caches.

<a name="usage"></a>

```text
usage: a-guavajam-static-website-generator update [-h] --repo REPO [--output OUTPUT]
                                                  [--site-origin SITE_ORIGIN]
                                                  [--ref REF] [--remote REMOTE]
                                                  [--no-fetch] [--rebuild]
                                                  [--trusted-gpg-fingerprint TRUSTED_GPG_FINGERPRINT | --ssh-allowed-signers SSH_ALLOWED_SIGNERS]
```

<a name="arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `--repo` | Path to the source Git repository. | Required | — | — |
| `--output` | Managed root for cached and currently selected site generations. | Optional | `.build/site` | — |
| `--site-origin` | Optional deployed HTTP(S) origin for link classification | Optional | — | — |
| `--ref` | Publication history ref to update. | Optional | `refs/heads/guavajam` | — |
| `--remote` | Remote supplying the selected ref. | Optional | `origin` | — |
| `--no-fetch` | read the selected local branch, e.g. an independently refreshed mirror | Optional | no | — |
| `--rebuild` | requalify views without using the private render cache | Optional | no | — |
| `--trusted-gpg-fingerprint` | Externally trusted GPG fingerprint; repeat for multiple trusted signers. | See alternatives; repeatable | — | — |
| `--ssh-allowed-signers` | External SSH allowed-signers policy file. | See alternatives | — | — |

<a name="alternatives-1"></a>

Choose at most one of `--trusted-gpg-fingerprint`; `--ssh-allowed-signers`.
