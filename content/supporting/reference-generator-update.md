---
title: "a-guavajam-static-website-generator update"
abstract: "Fetch and verify selected history and atomically select a complete generation."
metadata:
  Kind: Contract
  Topic: ["Reading","Publication"]
  Component: "a-guavajam-static-website-generator"
---

<a name="metadata"></a>

<a name="usage"></a>

```text
a-guavajam-static-website-generator update --repo REPO [--output OUTPUT] [--ref REF] [--remote REMOTE] [--site-origin ORIGIN] [--no-fetch] [--rebuild] [--trusted-gpg-fingerprint FINGERPRINT | --ssh-allowed-signers FILE]
```

<a name="arguments"></a>

Defaults: .build/site, refs/heads/guavajam, origin. If no CLI trust option, consult external TRUSTED_GPG_FINGERPRINT or SSH_ALLOWED_SIGNERS; default SSH file ~/.config/guavajam/allowed_signers. --no-fetch uses a selected local ref; --rebuild requalifies views.
