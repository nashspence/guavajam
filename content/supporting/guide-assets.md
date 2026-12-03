---
title: "Publishing with external assets"
abstract: "Follow an original file through private staging, a reviewed draft, accepted source, public delivery and retention."
metadata:
  Component: "guavajam"
  Basis: Authored
---

<a name="metadata"></a>

<a name="start"></a>

Suppose your field note now needs a photograph. A Git commit can preserve its textual reference without holding the photograph itself. We need to know which bytes are intended, retain them while the draft is private, and disclose them only after the source has been accepted.

<a name="context"></a>

This is an operational guide, not an observed provider transcript. Begin inside the pinned tool shell established by [Software and releases](guide-software.md#prerequisite), or [resume it](guide-software.md#resume). You also need a real work authoring checkout, its protected publication history and trusted publisher signing configuration, a readable PNG, and an existing private S3-compatible store with an approved HTTPS delivery origin. Storage and deployment setup depend on your operator; the [storage and delivery contract](contract-asset-operations.md) identifies the exact capabilities and credential boundaries. If you do not yet have these, stop here and prepare them; uploading bytes is not provisioning a store.

<a name="identity"></a>

## Establish the identity and privately stage the photograph

<a name="inputs"></a>

Run from the authoring Git root on a private draft branch, not the accepted publication branch, in a dedicated Bash shell. Keep the original and owner-only credential files outside the work. Stop on any failed command. Enter actual absolute paths to your photograph and your staging configuration, and the approved origin (for example an operator-configured https://assets.example.org, not an S3 endpoint).

<a name="setup"></a>

```sh
read -r -p 'Original PNG path: ' FIGURE
read -r -p 'Staging credential file: ' STAGING
read -r -p 'Approved HTTPS asset origin: ' ASSET_ORIGIN
python - "$ASSET_ORIGIN" <<'PY'
import json, sys
from pathlib import Path
policy = Path('content/asset-policy.json')
if policy.exists():
    assert json.loads(policy.read_text()) == {'origin': sys.argv[1]}, 'Existing origin differs; review before proceeding'
else:
    with policy.open('x') as f:
        f.write(json.dumps({'origin': sys.argv[1]}) + '\n')
PY
```

<a name="policy"></a>

The command creates a policy only when absent and otherwise checks that the existing origin matches your selection. It never replaces an existing policy. Previous editions keep their declared identities. Check that the approved origin is actually configured for delivery.

<a name="prepare"></a>

```sh
guavajam prepare-asset "$FIGURE"
S3_ENV="$STAGING" guavajam assets upload "$FIGURE"
```

<a name="staged"></a>

Preparation identifies the bytes and their canonical URL; upload verifies private stored bytes and produces the URL and a suggested Markdown reference. It does not authorize anonymous delivery. Copy the actual emitted image link into the manuscript, with meaningful alternative text, and review the resulting content. [Native preparation](reference-command-prepare-asset.md) and [Native upload](reference-command-assets.md#upload-usage) define their interfaces; [Asset identity](contract-asset-identity.md) and [Media](contract-media.md) describe the source declarations.

<a name="pin"></a>

## Qualify the committed draft

<a name="private-read"></a>

Use a separate read-only credential file for qualification. If your policy requires Object Lock, use the [native pinning interface](reference-command-asset-pin.md) with supported immutable versions and an explicit future retention commitment before proceeding. Pinning and private qualification do not publish assets. After reviewing the photograph and manuscript, stage the content, validate, and commit the draft on a private authoring branch. This command sequence assumes that branch is already checked out and is not the accepted publication branch.

<a name="qualify"></a>

```sh
read -r -p 'Private read credential file: ' PRIVATE_READ
git add content
guavajam validate-sources
git commit --no-gpg-sign -m 'Add reviewed photograph'
DRAFT=$(git rev-parse HEAD)
S3_ENV="$PRIVATE_READ" guavajam publication-prepare --revision "$DRAFT"
```

<a name="observations"></a>

Inspect the result: it should name DRAFT and the privately verified asset inventory; public_delivery_verified remains false. Preparation includes [private asset qualification](reference-command-assets-qualify.md). If bytes or pins fail verification, correct the draft or staging; do not authorize release. Review exact source and accept it through your normal signed publication process described in [Following a publication](guide-publish.md).

<a name="release"></a>

## Authorize delivery of the accepted edition

<a name="accepted"></a>

This step begins only after trusted signed integration and an operator-reviewed remote publication tip. Select REV as the exact accepted edition, not the private draft SHA unless it actually became the accepted signed revision. TIP is the exact remote guavajam tip you reviewed independently. Use the source checkout containing those objects, the external signer policy, private read credentials and a separate release-prefix authority. Review the result before authorizing any irreversible write.

<a name="release-example"></a>

```sh
read -r -p 'Full accepted edition SHA: ' REV
read -r -p 'Full reviewed remote publication tip SHA: ' TIP
read -r -p 'External allowed-signers file: ' SIGNERS
read -r -p 'Separate release credential file: ' RELEASE_ENV
S3_ENV="$PRIVATE_READ" guavajam assets-release --revision "$REV" \
  --expected-tip "$TIP" --release-env "$RELEASE_ENV" \
  --ssh-allowed-signers "$SIGNERS"
```

<a name="release-detail"></a>

The default plans and verifies; it does not write release records. Only an authorized operator intending public disclosure repeats that command with --apply. It checks the accepted history and rechecks the remote tip before writes. Confirmed release records remain in force even after a later partial failure; reconcile and retry the same revision. See the [native release declaration](reference-command-assets-release.md) and [asset custody and release records](contract-asset-custody.md).

<a name="anonymous"></a>

When the release is applied and the gateway is serving the selected source, enter the checked-out accepted work (not a private draft) and run the [public verification command](reference-command-verify-assets.md):

<a name="delivery-check"></a>

```sh
guavajam verify-assets
```

<a name="delivery"></a>

Successful verification of delivered bytes is distinct from preparing private bytes or signing a work. Configure the public gateway through its [native interface](reference-command-gateway.md) and external [deployment prerequisites](contract-asset-operations.md); no release credentials belong in the gateway.

<a name="maintain"></a>

## Retain what has been accepted

<a name="maintenance"></a>

Maintenance considers the entire publication ancestry and other retained roots, not just the latest references. Do not infer safety of deletion from one document disappearing. Use a reviewed collection plan and the trusted, separately authorized workflow; pause concurrent roots, lease and storage changes before applying it. [Native collection](reference-command-assets.md#gc-usage), [workflow requests](reference-command-asset-workflow.md) and [maintenance policy](reference-command-asset-policy.md) describe the interface. [Preservation](guide-preserve.md) retains the actual dependencies of a particular edition.
