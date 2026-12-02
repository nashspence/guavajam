---
title: "Managing assets"
abstract: "Stage, qualify, release and maintain external content without confusing verified custody with public disclosure."
metadata:
  Kind: Guide
  Topic: ["Assets","Custody","Delivery"]
  Component: "guavajam"
---

<a name="metadata"></a>

<a name="identity"></a>

## Establish the asset identity

<a name="prepare"></a>

Declare an approved HTTPS origin in `content/asset-policy.json`. Prepare and upload reviewed bytes using external staging credentials. The first operation computes an identity without uploading; the second verifies private storage.

<a name="prepare-example"></a>

```sh
guavajam prepare-asset ./figure.png
S3_ENV=../staging.env guavajam assets upload ./figure.png
```

<a name="identity-links"></a>

See [Asset identity](contract-asset-identity.md), [Media](contract-media.md), [Asset preparation](reference-command-prepare-asset.md), and [Upload and collection](reference-command-assets.md).

<a name="pin"></a>

## Qualify private custody

<a name="pin-detail"></a>

Use [asset pinning](reference-command-asset-pin.md) to hash stored bytes and bind an immutable version and optional retention. Use [private qualification](reference-command-assets-qualify.md) and [publication preparation](reference-command-publication-prepare.md) for the exact committed draft. Retention is an explicit storage commitment, not a substitute for bytes or signer trust.

<a name="release"></a>

## Authorize public delivery

<a name="release-example"></a>

```sh
S3_ENV=../private-read.env guavajam assets-release --revision "$REV" \
  --expected-tip "$TIP" --release-env ../release.env \
  --ssh-allowed-signers ../allowed-signers
```

<a name="release-detail"></a>

TIP is the exact reviewed remote publication tip. The default is a plan; add `--apply` only after approving disclosure. The operation checks acceptance and rechecks the tip before public writes. Issued release records are not retracted by a later error. Reconcile and retry the same revision. See [Custody and release](contract-asset-custody.md) and [Release command](reference-command-assets-release.md).

<a name="anonymous"></a>

After release, `guavajam verify-assets` checks anonymous delivery; [verification](reference-command-verify-assets.md) does not release objects. [Gateway operation](reference-command-gateway.md) and [delivery configuration](contract-asset-operations.md) describe the supplied Cloudflare and local gateway paths.

<a name="maintain"></a>

## Maintain without losing evidence

<a name="maintain-detail"></a>

Preview collection before applying it. Preserve accepted publication ancestry, other declared roots and independently retained private leases. Never infer abandonment from the latest edition alone. Review [maintenance and storage configuration](contract-asset-operations.md), [asset workflow](reference-command-asset-workflow.md), and [asset policy](reference-command-asset-policy.md).
