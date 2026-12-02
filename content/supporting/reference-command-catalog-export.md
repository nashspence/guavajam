---
title: guavajam catalog-export
abstract: Native command syntax and parser defaults.
---

<a name="scope"></a>

Generated from the native `guavajam catalog-export` parser. This reference describes syntax; the manuscript explains tasks, trust, outputs and failures.

<a name="usage"></a>

```text
usage: guavajam catalog-export [-h] [--repo REPO] [--ref REF] [--output OUTPUT]
                               [--previous-catalog PREVIOUS_CATALOG]
                               (--trusted-gpg-fingerprint TRUSTED_GPG_FINGERPRINT | --ssh-allowed-signers SSH_ALLOWED_SIGNERS)

Export one work's verified first-parent edition history from Git objects.

options:
  -h, --help            show this help message and exit
  --repo REPO
  --ref REF
  --output OUTPUT
  --previous-catalog PREVIOUS_CATALOG
  --trusted-gpg-fingerprint TRUSTED_GPG_FINGERPRINT
  --ssh-allowed-signers SSH_ALLOWED_SIGNERS
```

<a name="arguments"></a>

| Argument | Required | Default | Choices | Type |
| --- | --- | --- | --- | --- |
| -h, --help | no | ==SUPPRESS== | — | — |
| --repo | no | . | — | Path |
| --ref | no | refs/heads/guavajam | — | — |
| --output | no | .build/guavajam/CATALOG.json | — | Path |
| --previous-catalog | no | — | — | Path |
| --trusted-gpg-fingerprint | no | [] | — | — |
| --ssh-allowed-signers | no | — | — | Path |
