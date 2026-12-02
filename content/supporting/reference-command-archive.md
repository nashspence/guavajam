---
title: guavajam archive
abstract: Native command syntax and parser defaults.
---

<a name="scope"></a>

Generated from the native `guavajam archive` parser. This reference describes syntax; the manuscript explains tasks, trust, outputs and failures.

<a name="usage"></a>

```text
usage: guavajam archive [-h] --revision REVISION --directory DIRECTORY
                        (--trusted-gpg-fingerprint TRUSTED_GPG_FINGERPRINT | --ssh-allowed-signers SSH_ALLOWED_SIGNERS)
                        {export,check}

Preserve signed source Git objects and deduplicated assets; verify against external
trust.

positional arguments:
  {export,check}

options:
  -h, --help            show this help message and exit
  --revision REVISION
  --directory DIRECTORY
  --trusted-gpg-fingerprint TRUSTED_GPG_FINGERPRINT
  --ssh-allowed-signers SSH_ALLOWED_SIGNERS
```

<a name="arguments"></a>

| Argument | Required | Default | Choices | Type |
| --- | --- | --- | --- | --- |
| -h, --help | no | ==SUPPRESS== | — | — |
| operation | yes | — | export, check | — |
| --revision | yes | — | — | — |
| --directory | yes | — | — | Path |
| --trusted-gpg-fingerprint | no | [] | — | — |
| --ssh-allowed-signers | no | — | — | Path |
