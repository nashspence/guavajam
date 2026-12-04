---
title: "Optional website deployment and private preview"
abstract: "The supplied Compose, Pages and private preview boundaries, with external configuration rather than source authority."
metadata:
  type: contract element
  component: "a-guavajam-static-website-generator"
  basis: authored
---

<a name="metadata"></a>

<a name="purpose"></a>

A *deployment* makes a generated website available through a running service. These settings belong to the operator who runs that service. [Website generation and search](guide-read.md) first shows how to make a local site and check what it represents.

<a name="public"></a>

## Public service

<a name="public-config"></a>

| Setting | Purpose |
| --- | --- |
| GUAVAJAM_INDEX_URL | Public repository list |
| GUAVAJAM_TRUST_FILE | Operator trust policy inside service |
| GUAVAJAM_TRUST_DIR | Host-side read-only trust material |
| GUAVAJAM_POLL_SECONDS | Update cadence; default 300 for updater |
| GUAVAJAM_SITE_ORIGIN | Optional deployment origin for link classification |
| GUAVAJAM_BIND_ADDRESS, GUAVAJAM_PORT | Bind address and port; defaults 127.0.0.1 and 8080 |

<a name="state"></a>

The updater owns private state and selects complete verified generations. Serve only the selected public representation, not private cache or state. Pages deployment retains a protected independent checkpoint before deploying artifacts.

<a name="local-assets"></a>

## Local asset service

<a name="local-config"></a>

The optional local-assets profile uses ASSET_HOST, S3_ENDPOINT, S3_REGION, S3_BUCKET, SEAWEEDFS_IDENTITIES, S3_ACCESS_KEY_ID_FILE, S3_SECRET_ACCESS_KEY_FILE, GUAVAJAM_ASSET_PORT and GUAVAJAM_S3_PORT. Keep delivery secrets in read-only external files and use separate staging/release/maintenance authorities. Default local ports are 8081 and 8333. Do not serve private buckets directly.

<a name="preview"></a>

## Reviewing privately

<a name="preview-config"></a>

The private-preview profile uses GUAVAJAM_PREVIEW_SOURCE, GUAVAJAM_PREVIEW_REF, GUAVAJAM_PREVIEW_ORIGIN, GUAVAJAM_PREVIEW_INPUTS, GUAVAJAM_PREVIEW_PORT and a private session token plus read-only S3 environment. The preview service keeps local source and credentials read-only; use authenticated operator-controlled HTTPS ingress for remote access. The default host bind is local. The disposable Docker preview uses GUAVAJAM_PREVIEW_IMAGE for a reviewed image and optional S3_ENV. No draft becomes an accepted publication by previewing.

<a name="owners"></a>

See [Compose definition](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/some-implementations/a-guavajam-static-website-generator/compose.yaml), [example configuration](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/some-implementations/a-guavajam-static-website-generator/deploy/compose.env.example), [preview](reference-generator-preview.md), [Docker preview](reference-generator-preview-docker.md) and [collection index](contract-index.md).
