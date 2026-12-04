---
title: "Asset identity and source policy"
abstract: "Content-addressed HTTPS locators, approved origin, exact bytes and media-type constraints."
metadata:
  type: contract element
  component: "guavajam"
  basis: authored
---

<a name="metadata"></a>

<a name="purpose"></a>

An *asset* is a file used by a work. Its *digest* is a calculated value used to check that its bytes have not changed. These rules connect the file, its address and the permitted place to obtain it. Follow [Publishing with external files](guide-assets.md) to use them.

<a name="policy"></a>

## Approved origin

<a name="policy-data"></a>

The committed policy at content/asset-policy.json contains only origin, a canonical approved HTTPS origin. Asset URLs have /sha256/ followed by a lowercase 64-character digest and an approved extension. Origin authorization is a source declaration, not a credential or release record. The URL names an identity; consumers verify the bytes.

<a name="example"></a>

```json
{"origin":"https://assets.example.org"}
```

<a name="types"></a>

## Types and bounds

<a name="types-detail"></a>

PNG, JPEG, WebP and SVG are validated image types. Opaque bin downloads are not executable presentation. MP3, MP4 and WebVTT have their native typed handling and additional validation; see [Media](contract-media.md). The current image and aggregate source budgets and MIME declarations are in [native source declarations](reference-source-contract.md). The asset mapping limits MP3/MP4 bytes separately from images. Fail on invalid, oversized or mismatched bytes rather than silently substituting a representation.

<a name="verify"></a>

Public verification checks declared references and anonymous delivery; private qualification uses external storage credentials and pinned identity. See [Asset preparation](reference-command-prepare-asset.md), [Public verification](reference-command-verify-assets.md), and [Asset custody](contract-asset-custody.md). The native [policy](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/src/guavajam/asset_policy.py) owns the exact URL and format tests.
