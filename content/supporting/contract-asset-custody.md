---
title: "Private asset custody and public release"
abstract: "Exact storage identities, retention commitments, release records and the separate authority to expose bytes."
metadata:
  type: contract element
  component: "guavajam"
  basis: authored
---

<a name="metadata"></a>

<a name="purpose"></a>

An *asset* is a file used by a work, such as an image or recording. *Custody* means keeping the file and controlling access to it. The records below distinguish keeping a file privately from authorizing its public delivery. Follow [Publishing with external files](guide-assets.md) for the steps.

<a name="pin"></a>

## Private mapping record

<a name="pin-fields"></a>

| Field | Meaning |
| --- | --- |
| schema | guavajam.asset.v1 |
| sha256, extension | Exact key identity |
| version_id | Provider object version or null |
| etag | Valid provider entity tag |
| byte_count | Bounded nonnegative integer, nonzero except bin |
| content_type | Exact media type for extension |
| retain_until | Epoch milliseconds or null |
| retention_mode | governance or compliance when retention declared; otherwise null |

<a name="pin-rules"></a>

The pin contains exactly these fields. A retention commitment requires an immutable version, valid time and mode. The storage object, private pin and observed metadata must agree. A private pin neither makes an object public nor authorizes changing existing identity. The native mapping validator owns these constraints.

<a name="release"></a>

## Public release record

<a name="release-fields"></a>

A guavajam.asset-release.v1 record has exactly schema, publication (the issuing accepted edition SHA), origin (canonical policy origin), and asset (the validated pin). Release records preserve their original issuing authority and exact byte/version identity. The public gateway relies on the release prefix, not the existence of a staged blob or private pin.

<a name="operation"></a>

A release request independently verifies the exact accepted edition and exact remote tip, validates all mappings and rechecks the tip before public writes. Read-only planning does not apply or verify anonymous delivery. Failure after confirmed writes is not permission to retract those writes. Retry against the same accepted edition. The result record guavajam.asset-release-result.v1 includes revision, publication_tip, assets count, applied and public_delivery_verified.

<a name="prepare"></a>

The preparation record guavajam.publication-preparation.v1 records revision, source_tree, content_tree, manuscript, assets_verified, public_delivery_verified, retention_verified, assets and asset_origin. A privately qualified draft does not assert public delivery.

<a name="owners"></a>

Native [mapping validator](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/src/guavajam/gateway_index.py), [release](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/src/guavajam/asset_release.py), [preparation](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/src/guavajam/prepare_publication.py), [release tests](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/tests/guavajam/test_asset_release.py), and [asset operations](contract-asset-operations.md).
