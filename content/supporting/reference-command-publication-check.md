---
title: guavajam publication-check
abstract: Native command syntax and parser defaults.
---

<a name="scope"></a>

Generated from the native `guavajam publication-check` parser. This reference describes syntax; the manuscript explains tasks, trust, outputs and failures.

<a name="usage"></a>

```text
usage: guavajam publication-check [-h] [--repo REPO] --revision REVISION
                                  (--trusted-gpg-fingerprint FINGERPRINTS | --ssh-allowed-signers SSH_ALLOWED_SIGNERS)
                                  [--offline] [--anchor ANCHOR] [--document DOCUMENT]

Verify a GuavaJam source snapshot directly from its signed Git commit. No tag, release,
account, URL or rendered HTML is part of edition identity. Trust anchors must be
supplied externally to the source commit under review. Discovery separately establishes
acceptance on a selected first-parent history. The command never signs, publishes,
uploads or mutates a repository.

options:
  -h, --help            show this help message and exit
  --repo REPO
  --revision REVISION   full Git commit SHA-1, never branch or tag
  --trusted-gpg-fingerprint FINGERPRINTS
  --ssh-allowed-signers SSH_ALLOWED_SIGNERS
  --offline             inspect signature and source only; cannot qualify publication
                        assets
  --anchor ANCHOR
  --document DOCUMENT   full reviewed supporting-document path in the published work
```

<a name="arguments"></a>

| Argument | Required | Default | Choices | Type |
| --- | --- | --- | --- | --- |
| -h, --help | no | ==SUPPRESS== | — | — |
| --repo | no | . | — | — |
| --revision | yes | — | — | — |
| --trusted-gpg-fingerprint | no | — | — | — |
| --ssh-allowed-signers | no | — | — | — |
| --offline | no | False | — | — |
| --anchor | no | — | — | — |
| --document | no | — | — | — |
