---
title: "a-guavajam-static-website-generator render"
abstract: "Render an exact Git revision into a disposable view."
metadata:
  Kind: Contract
  Topic: ["Reading","Trust"]
  Component: "a-guavajam-static-website-generator"
---

<a name="metadata"></a>

<a name="usage"></a>

```text
a-guavajam-static-website-generator render --repo REPO --revision REVISION --output OUTPUT [--site-origin ORIGIN] (--trusted-gpg-fingerprint FINGERPRINT | --ssh-allowed-signers FILE | --unsigned-preview)
```

<a name="arguments"></a>

Select one of GPG fingerprints, SSH allowed signers, or explicit unsigned preview. The direct invocation without render is also supported. --site-origin is optional.
