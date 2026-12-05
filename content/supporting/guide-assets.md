---
title: "Publishing with external files"
abstract: "A local image, private staging, signed acceptance, release and delivery verification."
metadata:
  type: workflow
  component: guavajam
  basis: authored
  architecture: "x86-64"
  host: "ubuntu 24.04"
  os: "debian 12"
  shell: "dash"
  storage: "seaweedfs 4.53"
---

<a name="metadata"></a>

<a name="start"></a>

I used a coding agent to add an image to a local work, stage it privately, accept a signed edition and release the image. An *asset* is a separate file referenced by the text. Git retains its identity and address; its bytes are stored separately.

<a name="context"></a>

The [receipt](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/assets/receipt.json) retains grouped commands, their output and their exit codes. I used a sample PNG and a disposable SeaweedFS 4.53 S3 service. The commands ran in Debian 12 with dash, on an Ubuntu 24.04 host. The separate HTTPS gateway used `https://assets.publisher.test` only inside the disposable network. Object Lock was not enabled. This was separate from the minimal Ubuntu installation recording.

<a name="identity"></a>

## Local example

<a name="inputs"></a>

I used the [software-owned exercise](https://github.com/nashspence/guavajam/blob/e85a5703572120469f86bda6f99217dce0b68080/tests/repository/workflow_assets.py) with Docker, Compose and OpenSSL available. The fixture prepared the disposable service and recorded the command groups below; it removed its temporary containers and storage afterward. Its receipt distinguishes the Debian command container, Ubuntu host and SeaweedFS service.

<a name="prepared-inputs"></a>

The program supplied a signed initial edition, local Git remote, disposable signing key, sample PNG, and separate staging, private-read and release credential files outside the work. Its Debian *container* was a separate command environment managed by Docker on the Ubuntu host. [Storage and delivery](contract-asset-operations.md) describes the settings and permissions.

<a name="setup"></a>

1. I supplied the image path, staging credential file and HTTPS origin, and checked the asset policy.

   ```sh
   printf '%s' 'Original PNG path: ' >&2
   IFS= read -r FIGURE
   printf '%s' 'Staging credential file: ' >&2
   IFS= read -r STAGING
   printf '%s' 'Approved HTTPS asset origin: ' >&2
   IFS= read -r ASSET_ORIGIN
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

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/assets/receipt.json)).

   Standard error excerpt:

   > ```text
   > Original PNG path: Staging credential file: Approved HTTPS asset origin:
   > ```

<a name="policy"></a>

The supplied image path, staging credential file and local HTTPS origin were entered. The command group created the asset policy if absent and otherwise checked its origin without replacing it.

<a name="prepare"></a>

2. I identified the image and uploaded it to private storage.

   ```sh
   guavajam prepare-asset "$FIGURE"
   S3_ENV="$STAGING" guavajam assets upload "$FIGURE"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/assets/receipt.json)).

   Standard output excerpt:

   > ```text
   > Object: sha256/159e247545db0924ecc0f45ddf012a07e9669277d3d977218e31033a45bca253.png
   > URL: https://assets.publisher.test/sha256/159e247545db0924ecc0f45ddf012a07e9669277d3d977218e31033a45bca253.png
   > Content-Type: image/png
   > Cache-Control: public, max-age=31536000, immutable
   > Bytes: 82
   > Uploaded and privately verified (not released): https://assets.publisher.test/sha256/159e247545db0924ecc0f45ddf012a07e9669277d3d977218e31033a45bca253.png
   > ![Describe the image](https://assets.publisher.test/sha256/159e247545db0924ecc0f45ddf012a07e9669277d3d977218e31033a45bca253.png)
   > ```

<a name="staged"></a>

The first command reported the SHA-256 identity and *canonical URL*, the address prescribed by that identity. The upload privately checked the bytes and printed an image link. The gateway still returned `404`: no release had occurred. Related specs: [Native preparation](reference-command-prepare-asset.md), [Native upload](reference-command-assets.md#upload-usage), [Asset identity](contract-asset-identity.md) and [Media](contract-media.md).

<a name="image-link"></a>

3. I added the reviewed image link to the manuscript.

   ```sh
   printf '%s' 'Reviewed image Markdown: ' >&2
   IFS= read -r IMAGE_LINK
   printf '\n%s\n' "$IMAGE_LINK" >> content/manuscript.md
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/assets/receipt.json)).

   Standard error excerpt:

   > ```text
   > Reviewed image Markdown:
   > ```

<a name="pin"></a>

## Draft

<a name="private-read"></a>

The image link used `Blue sample image` as alternative text. The separate read-only credential file was used for preparation. [Pinning](reference-command-asset-pin.md) describes retention options outside the exercise.

<a name="qualify"></a>

1. I saved and checked the draft using separate private-read credentials.

   ```sh
   printf '%s' 'Private read credential file: ' >&2
   IFS= read -r PRIVATE_READ
   git add content
   guavajam validate-sources
   git commit --no-gpg-sign -m 'Add reviewed image'
   DRAFT=$(git rev-parse HEAD)
   S3_ENV="$PRIVATE_READ" guavajam publication-prepare --revision "$DRAFT"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/assets/receipt.json)).

   Standard output excerpt:

   > ```text
   > Source policy passed: 2 tracked paths checked
   > [draft e5ed2f7] Add reviewed image
   >  2 files changed, 3 insertions(+)
   >  create mode 100644 content/asset-policy.json
   > {
   >   "asset_origin": "https://assets.publisher.test",
   >   "assets": [
   >     {
   >       "byte_count": 82,
   > ...
   >   "revision": "e5ed2f726cd2aa0b6dce4a943e2351d4df397026",
   >   "schema": "guavajam.publication-preparation.v1",
   >   "source_tree": "57fc7da68a3b2f5797942afa26b528b0af7d6387"
   > }
   > ```

   Standard error excerpt:

   > ```text
   > Private read credential file:
   > ```

<a name="observations"></a>

The preparation result named the draft and one image, with `assets_verified: true` and `public_delivery_verified: false`. The release record was absent and the gateway still returned `404`. [Private asset qualification](reference-command-assets-qualify.md) describes the preparation checks.

<a name="release"></a>

## Signed edition and release plan

<a name="accepted"></a>

The signing key belonged only to the local example. `REV` named the accepted edition and `TIP` named the remote publication tip. [Checking a publication](guide-publish.md) records independent checks on accepted history.

<a name="accept-example"></a>

1. I signed and accepted the example edition and compared its revision with the local remote tip.

   ```sh
   git commit --amend -S -m 'Publish example image'
   git switch guavajam
   git merge --no-ff -S draft -m 'Accept example image'
   git push origin guavajam
   REV=$(git rev-parse HEAD)
   REMOTE_LINE=$(git ls-remote origin refs/heads/guavajam)
   TIP=$(printf '%s\n' "$REMOTE_LINE" | cut -f1)
   printf '%s\n' "$REV" "$TIP"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/assets/receipt.json)).

   Standard output excerpt:

   > ```text
   > [draft 33301d8] Publish example image
   >  Date: Sat Dec 5 02:02:11 2026 +0000
   >  2 files changed, 3 insertions(+)
   >  create mode 100644 content/asset-policy.json
   > Merge made by the 'ort' strategy.
   >  content/asset-policy.json | 1 +
   >  content/manuscript.md     | 2 ++
   >  2 files changed, 3 insertions(+)
   >  create mode 100644 content/asset-policy.json
   > af26221fa9503e85ed688ee271196e3b13aba622
   > af26221fa9503e85ed688ee271196e3b13aba622
   > ```

   Standard error excerpt:

   > ```text
   > Switched to branch 'guavajam'
   > To /tmp/guavajam-assets-workflow-k70zac9z/publication.git
   >    d8a31c4..af26221  guavajam -> guavajam
   > ```

<a name="release-example"></a>

2. I produced a release plan without applying it.

   ```sh
   printf '%s' 'External allowed-signers file: ' >&2
   IFS= read -r SIGNERS
   printf '%s' 'Separate release credential file: ' >&2
   IFS= read -r RELEASE_ENV
   S3_ENV="$PRIVATE_READ" guavajam assets-release --revision "$REV" \
     --expected-tip "$TIP" --release-env "$RELEASE_ENV" \
     --ssh-allowed-signers "$SIGNERS"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/assets/receipt.json)).

   Standard output excerpt:

   > ```text
   > {"applied": false, "assets": 1, "public_delivery_verified": false, "publication_tip": "af26221fa9503e85ed688ee271196e3b13aba622", "revision": "af26221fa9503e85ed688ee271196e3b13aba622", "schema": "guavajam.asset-release-result.v1"}
   > ```

   Standard error excerpt:

   > ```text
   > External allowed-signers file: Separate release credential file:
   > ```

<a name="release-detail"></a>

The plan reported `applied: false` and named the reviewed tip, revision and one image. The record also confirmed that no release record had been written. The [release command](reference-command-assets-release.md) and [release records](contract-asset-custody.md) describe the authority checks.

<a name="anonymous"></a>

## Release and delivery

<a name="apply-example"></a>

1. I applied the release to the local gateway.

   ```sh
   S3_ENV="$PRIVATE_READ" guavajam assets-release --revision "$REV" \
     --expected-tip "$TIP" --release-env "$RELEASE_ENV" \
     --ssh-allowed-signers "$SIGNERS" --apply
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/assets/receipt.json)).

   Standard output excerpt:

   > ```text
   > {"applied": true, "assets": 1, "public_delivery_verified": true, "publication_tip": "af26221fa9503e85ed688ee271196e3b13aba622", "revision": "af26221fa9503e85ed688ee271196e3b13aba622", "schema": "guavajam.asset-release-result.v1"}
   > ```

<a name="delivery"></a>

The applied result reported `applied: true` and `public_delivery_verified: true`. An anonymous request returned `200` with the exact original PNG bytes and the accepted revision in its publication header. [Public verification](reference-command-verify-assets.md) describes the final check.

<a name="delivery-check"></a>

2. I checked the delivered image against its source reference.

   ```sh
   guavajam verify-assets
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/assets/receipt.json)).

   Standard output excerpt:

   > ```text
   > Verified source assets: 1 content-addressed HTTPS objects
   > ```

<a name="maintain"></a>

## Retained record

<a name="maintenance"></a>

The recording retains the source identities, file hashes and command results. The temporary service was removed. [Archiving and recovery](guide-preserve.md), [Native collection](reference-command-assets.md#gc-usage), [workflow requests](reference-command-asset-workflow.md), [maintenance policy](reference-command-asset-policy.md) and [gateway configuration](reference-command-gateway.md) describe separate operations. A release record is not undone by a later failure or by removing an image from the latest text.
