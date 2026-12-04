---
title: "Publishing with external files"
abstract: "Replay and inspect a local example of private staging, signed publication and file delivery."
metadata:
  type: guided workflow
  component: guavajam
  basis: authored
  os: debian 12
  architecture: x86-64
  shell: bash
  storage: seaweedfs 4.53
  host: ubuntu 24.04
---

<a name="metadata"></a>

<a name="start"></a>

Follow a completed local example that adds an image to a work, keeps it private through draft preparation, then releases it and checks the delivered copy. You can inspect its recording or replay the complete example. An *asset* is a separate file that the text refers to. The work keeps the file's identity and address in Git; the bytes are stored separately.

<a name="context"></a>

The [recording](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/assets/receipt.json) retains each command, its output and its *exit code*, the number reporting whether it completed successfully. The example uses a disposable local S3 service and a sample PNG. *S3* is a common interface for storing files. Its separate *gateway*, the server that delivers released files, uses `https://assets.publisher.test` inside the example's private network. The service keeps one version of each stored object and does not use Object Lock, a feature that prevents removal of particular versions for a stated period.

<a name="identity"></a>

## Run the example

<a name="inputs"></a>

For a replay, start in the tool shell from [Installation](guide-install.md#scope) or [Session setup](guide-resume.md#ready) on the host named in the metadata. Docker, its Compose command and OpenSSL must already be available. From the selected software checkout, run `.venv/bin/python tests/repository/workflow_assets.py --output /tmp/guavajam-assets-record`; choose a new output directory. The [example program](https://github.com/nashspence/guavajam/blob/2ba6730bc64a1bea2b0a9a628f614a6ad6303610/tests/repository/workflow_assets.py) prepares the service, runs the cells below automatically, and saves the results. It removes its temporary containers and storage afterward. Read the resulting `receipt.json`; a failed run retains its completed steps for inspection.

<a name="prepared-inputs"></a>

The example program supplies a signed initial edition, a local Git remote, a disposable signing key, a sample PNG, and separate staging, private-read and release credential files outside the work. It runs the commands in a Debian tool *container*, a separate environment managed by Docker; `os` describes that container and `host` describes the system running Docker. The cells below show the commands it executes and the prompts it fills. [Storage and delivery](contract-asset-operations.md) describes the settings and permissions.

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

The example program enters its prepared PNG path, staging credential file and local HTTPS origin. This cell creates the asset policy when absent and otherwise checks that its origin agrees. It leaves an existing policy intact.

<a name="prepare"></a>

```sh
guavajam prepare-asset "$FIGURE"
S3_ENV="$STAGING" guavajam assets upload "$FIGURE"
```

<a name="staged"></a>

The first command reports the file's SHA-256 identity and *canonical URL*, the address prescribed by that identity. The second uploads and privately checks the bytes, then prints an image link. The recorded gateway still returned `404`: the file was not released. Read [Native preparation](reference-command-prepare-asset.md), [Native upload](reference-command-assets.md#upload-usage), [Asset identity](contract-asset-identity.md) and [Media](contract-media.md) for their exact rules.

<a name="image-link"></a>

```sh
read -r -p 'Reviewed image Markdown: ' IMAGE_LINK
printf '\n%s\n' "$IMAGE_LINK" >> content/manuscript.md
```

<a name="pin"></a>

## Check the draft

<a name="private-read"></a>

The example program enters the image's emitted URL with `Blue sample image` as its alternative text. The next commands use the separate read-only credential file, validate the added source, and save an unsigned draft. [Pinning](reference-command-asset-pin.md) describes retention options outside this example.

<a name="qualify"></a>

```sh
read -r -p 'Private read credential file: ' PRIVATE_READ
git add content
guavajam validate-sources
git commit --no-gpg-sign -m 'Add reviewed image'
DRAFT=$(git rev-parse HEAD)
S3_ENV="$PRIVATE_READ" guavajam publication-prepare --revision "$DRAFT"
```

<a name="observations"></a>

Inspect the preparation result: it names the draft and its one image, with `assets_verified: true` and `public_delivery_verified: false`. The recorded release record is still absent and the gateway still returns `404`. See [private asset qualification](reference-command-assets-qualify.md). The recording also checks that the file identity agrees with the source reference.

<a name="release"></a>

## Accept the example edition

<a name="accepted"></a>

The supplied signing key belongs only to this disposable example. The following commands sign the draft, merge it into the example's publication history, and update its local remote. `REV` names the accepted edition; `TIP` names the remote publication tip. Compare their recorded values: they agree in this example. [Checking a publication](guide-publish.md) explains independent checks on accepted history.

<a name="accept-example"></a>

```sh
git commit --amend -S -m 'Publish example image'
git switch guavajam
git merge --no-ff -S draft -m 'Accept example image'
git push origin guavajam
REV=$(git rev-parse HEAD)
TIP=$(git ls-remote origin refs/heads/guavajam | cut -f1)
printf '%s\n' "$REV" "$TIP"
```

<a name="release-example"></a>

```sh
read -r -p 'External allowed-signers file: ' SIGNERS
read -r -p 'Separate release credential file: ' RELEASE_ENV
S3_ENV="$PRIVATE_READ" guavajam assets-release --revision "$REV" \
  --expected-tip "$TIP" --release-env "$RELEASE_ENV" \
  --ssh-allowed-signers "$SIGNERS"
```

<a name="release-detail"></a>

The example program supplies its external allowed-signers file and separate release credential file. Inspect the resulting plan: it names the accepted revision, its reviewed remote tip and one asset. It reports `applied: false`; the recording also checks that no release record was written. The [release command](reference-command-assets-release.md) and [release records](contract-asset-custody.md) describe the authority checks.

<a name="anonymous"></a>

## Release and check the image

<a name="apply-example"></a>

```sh
S3_ENV="$PRIVATE_READ" guavajam assets-release --revision "$REV" \
  --expected-tip "$TIP" --release-env "$RELEASE_ENV" \
  --ssh-allowed-signers "$SIGNERS" --apply
```

<a name="delivery"></a>

For this local sample, `--apply` authorizes delivery through the example gateway. The recorded result reports `applied: true` and `public_delivery_verified: true`. An anonymous request then returned `200` with the exact original PNG bytes and the accepted revision in its publication header. The final cell checks the work's referenced assets once more with [public verification](reference-command-verify-assets.md).

<a name="delivery-check"></a>

```sh
guavajam verify-assets
```

<a name="maintain"></a>

## Keep the result

<a name="maintenance"></a>

The completed recording shows private preparation, a release plan that wrote nothing, and successful delivery after explicit release. Keep its source revisions, file hashes and command results; the temporary service has been removed. For a work you intend to retain, [Archiving and recovery](guide-preserve.md) covers preserving an edition. [Native collection](reference-command-assets.md#gc-usage), [workflow requests](reference-command-asset-workflow.md), [maintenance policy](reference-command-asset-policy.md) and [gateway configuration](reference-command-gateway.md) describe operations outside this exercise. A release record is not undone by a later failure or by removing an image from the latest text.
