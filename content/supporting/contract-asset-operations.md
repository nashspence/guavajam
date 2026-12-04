---
title: "Storage, retention and delivery operations"
abstract: "Operator configuration, credential boundaries, conservative collection and gateway deployment."
metadata:
  type: contract element
  component: "guavajam"
  basis: authored
---

<a name="metadata"></a>

<a name="purpose"></a>

These rules are for the person who runs storage and delivery. *Retention* means keeping files for an agreed period; *collection* means finding and, when authorized, removing files under the stated rules. Begin with [Publishing with external files](guide-assets.md) for the publication path.

<a name="configuration"></a>

## External storage configuration

<a name="env"></a>

| Setting | Purpose |
| --- | --- |
| S3_ENV | Owner-only file for the operation's scoped credentials |
| S3_ENDPOINT, S3_REGION, S3_BUCKET | Existing private store identity |
| S3_ACCESS_KEY_ID, S3_SECRET_ACCESS_KEY | Scoped access credentials |
| S3_SESSION_TOKEN | Optional temporary session token |
| S3_ADDRESSING_STYLE | Endpoint addressing mode; starter uses path |
| S3_VERSIONING, S3_OBJECT_LOCK, S3_CONDITIONAL_WRITES | Explicit capabilities; starter defaults off |
| S3_RELEASE_ENV | Separate release authority for wrappers |
| REQUIRE_RETENTION | Explicit retention requirement in wrappers |

<a name="roles"></a>

Staging, private qualification, public release, read-only delivery and destructive maintenance use independently scoped permissions. The [installed credential template](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/src/guavajam/resources/storage/credentials.env.example) documents the supported names. Never commit credentials or private native records.

<a name="collection"></a>

## Retention and retirement

<a name="collection-rules"></a>

Collection retains complete publication ancestry, other remote branch and open PR tip trees, local working/staged roots, leases and permanent release mappings. Stable complete roots and bounded scanning are prerequisites; an incomplete scan is not evidence of absence. Private drafts in another clone may be outside observed roots; retain them separately. Destructive collection is a trusted maintenance operation with explicit apply. Pause concurrent root and storage mutations. Retirement requires exact branch tip and compare-and-delete, rejects publication/administrative/default branches and open PR roots, and uses separately scoped App authority.

<a name="maintenance"></a>

Use [assets gc and upload](reference-command-assets.md), [workflow requests](reference-command-asset-workflow.md), [policy configuration](reference-command-asset-policy.md) and [asset pinning](reference-command-asset-pin.md). APPLY, BRANCH, HEAD_SHA, ASSET_APP, RETAIN_UNTIL and RETENTION_MODE belong to their respective operation; plan first.

<a name="gateway"></a>

## Delivery gateway

<a name="gateway-rules"></a>

The supplied Cloudflare path is [gateway](reference-command-gateway.md); default is a no-provider plan. Applying requires external CLOUDFLARE_ENV and delivery-read S3_ENV, selected ASSET_WORKER (default guavajam-assets), and CLOUDFLARE_ZONE_ID for new domain configuration when required. Verify the intended host and account. The gateway serves release-authorized pinned identities, not arbitrary private object keys. The local optional deployment has its own [configuration](contract-deployment.md).

<a name="owners"></a>

Native [retention scanner](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/src/guavajam/manage_assets.py), [branch retirement](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/src/guavajam/asset_workflow.py), [gateway deployment](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/src/guavajam/deploy_asset_gateway.py) and [storage tests](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/tests/guavajam/test_asset_storage.py).
