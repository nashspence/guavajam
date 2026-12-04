---
title: "Publishing with external files"
abstract: "A local image, private staging, signed acceptance, release and delivery verification."
metadata:
  type: workflow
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

I used a coding agent to add an image to a local work, stage it privately, accept a signed edition and release the image. An *asset* is a separate file referenced by the text. Git retains its identity and address; its bytes are stored separately.

<a name="context"></a>

The [record](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/assets/receipt.json) contains grouped commands, their output and their *exit codes*, the numbers reporting completion. The exercise used a sample PNG and a disposable local S3 service. *S3* is an interface for storing files. The separate *gateway*, the server that delivers released files, used `https://assets.publisher.test` inside the private network. Object Lock was not enabled.

<a name="identity"></a>

## Local example

<a name="inputs"></a>

The agent ran the [example program](https://github.com/nashspence/guavajam/blob/2ba6730bc64a1bea2b0a9a628f614a6ad6303610/tests/repository/workflow_assets.py) from the selected checkout, with Docker, Compose and OpenSSL available. The program prepared the service and recorded the command groups below; afterward it removed its temporary containers and storage. [Installation](guide-install.md#scope) and [Session setup](guide-resume.md#ready) describe the base tools.

<a name="prepared-inputs"></a>

The program supplied a signed initial edition, local Git remote, disposable signing key, sample PNG, and separate staging, private-read and release credential files outside the work. Its Debian *container* was a separate command environment managed by Docker on the Ubuntu host. [Storage and delivery](contract-asset-operations.md) describes the settings and permissions.

<a name="setup"></a>

1. I supplied the image path, staging credential file and HTTPS origin, and checked the asset policy.

   Command:

   ```bash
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

   Observed exit code `0` ([recorded run](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/assets/receipt.json)):

   > *[No terminal output.]*

<a name="policy"></a>

The supplied image path, staging credential file and local HTTPS origin were entered. The command group created the asset policy if absent and otherwise checked its origin without replacing it.

<a name="prepare"></a>

2. I identified the image and uploaded it to private storage.

   Command:

   ```bash
   guavajam prepare-asset "$FIGURE"
   S3_ENV="$STAGING" guavajam assets upload "$FIGURE"
   ```

   Observed exit code `0` ([recorded run](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/assets/receipt.json)):

   Standard output:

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

The first command reported the SHA-256 identity and *canonical URL*, the address prescribed by that identity. The upload privately checked the bytes and printed an image link. The gateway still returned `404`: no release had occurred. Related specifications: [Native preparation](reference-command-prepare-asset.md), [Native upload](reference-command-assets.md#upload-usage), [Asset identity](contract-asset-identity.md) and [Media](contract-media.md).

<a name="image-link"></a>

3. I added the reviewed image link to the manuscript.

   Command:

   ```bash
   read -r -p 'Reviewed image Markdown: ' IMAGE_LINK
   printf '\n%s\n' "$IMAGE_LINK" >> content/manuscript.md
   ```

   Observed exit code `0` ([recorded run](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/assets/receipt.json)):

   > *[No terminal output.]*

<a name="pin"></a>

## Draft

<a name="private-read"></a>

The image link used `Blue sample image` as alternative text. The separate read-only credential file was used for preparation. [Pinning](reference-command-asset-pin.md) describes retention options outside the exercise.

<a name="qualify"></a>

4. I saved and checked the draft using separate private-read credentials.

   Command:

   ```bash
   read -r -p 'Private read credential file: ' PRIVATE_READ
   git add content
   guavajam validate-sources
   git commit --no-gpg-sign -m 'Add reviewed image'
   DRAFT=$(git rev-parse HEAD)
   S3_ENV="$PRIVATE_READ" guavajam publication-prepare --revision "$DRAFT"
   ```

   Observed exit code `0` ([recorded run](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/assets/receipt.json)):

   Standard output excerpt:

   > ```text
   > Source policy passed: 2 tracked paths checked
   > [draft c5a809b] Add reviewed image
   >  2 files changed, 3 insertions(+)
   >  create mode 100644 content/asset-policy.json
   > {
   >   "asset_origin": "https://assets.publisher.test",
   >   "assets": [
   >     {
   >       "byte_count": 82,
   >       "content_type": "image/png",
   >       "etag": "\"a66c6361fb27b8a3bde13b50a23ea6a5\"",
   >       "extension": "png",
   >       "key": "sha256/159e247545db0924ecc0f45ddf012a07e9669277d3d977218e31033a45bca253.png",
   > ...
   >   ],
   >   "assets_verified": true,
   >   "content_tree": "541bf3a895f45bce403c70771bb7bd475a8eb8bc",
   >   "manuscript": "content/manuscript.md",
   >   "public_delivery_verified": false,
   >   "retention_verified": false,
   >   "revision": "c5a809b25e17faa23dbab2cbeb384b17cdcf6a26",
   >   "schema": "guavajam.publication-preparation.v1",
   >   "source_tree": "57fc7da68a3b2f5797942afa26b528b0af7d6387"
   > }
   > ```

<a name="observations"></a>

The preparation result named the draft and one image, with `assets_verified: true` and `public_delivery_verified: false`. The release record was absent and the gateway still returned `404`. [Private asset qualification](reference-command-assets-qualify.md) describes the preparation checks.

<a name="release"></a>

## Signed edition and release plan

<a name="accepted"></a>

The signing key belonged only to the local example. `REV` named the accepted edition and `TIP` named the remote publication tip. [Checking a publication](guide-publish.md) records independent checks on accepted history.

<a name="accept-example"></a>

5. I signed and accepted the example edition and compared its revision with the local remote tip.

   Command:

   ```bash
   git commit --amend -S -m 'Publish example image'
   git switch guavajam
   git merge --no-ff -S draft -m 'Accept example image'
   git push origin guavajam
   REV=$(git rev-parse HEAD)
   TIP=$(git ls-remote origin refs/heads/guavajam | cut -f1)
   printf '%s\n' "$REV" "$TIP"
   ```

   Observed exit code `0` ([recorded run](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/assets/receipt.json)):

   Standard output:

   > ```text
   > [draft c9042b7] Publish example image
   >  Date: Fri Dec 4 05:44:44 2026 +0000
   >  2 files changed, 3 insertions(+)
   >  create mode 100644 content/asset-policy.json
   > Merge made by the 'ort' strategy.
   >  content/asset-policy.json | 1 +
   >  content/manuscript.md     | 2 ++
   >  2 files changed, 3 insertions(+)
   >  create mode 100644 content/asset-policy.json
   > 98c7c094fca04b5c19c57bc8805b838a7e5ec598
   > 98c7c094fca04b5c19c57bc8805b838a7e5ec598
   > ```

   Standard error:

   > ```text
   > Switched to branch 'guavajam'
   > To /tmp/guavajam-assets-workflow-e27agkb8/publication.git
   >    44d0a6d..98c7c09  guavajam -> guavajam
   > ```

<a name="release-example"></a>

6. I produced a release plan without applying it.

   Command:

   ```bash
   read -r -p 'External allowed-signers file: ' SIGNERS
   read -r -p 'Separate release credential file: ' RELEASE_ENV
   S3_ENV="$PRIVATE_READ" guavajam assets-release --revision "$REV" \
     --expected-tip "$TIP" --release-env "$RELEASE_ENV" \
     --ssh-allowed-signers "$SIGNERS"
   ```

   Observed exit code `0` ([recorded run](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/assets/receipt.json)):

   Standard output:

   > ```text
   > {"applied": false, "assets": 1, "public_delivery_verified": false, "publication_tip": "98c7c094fca04b5c19c57bc8805b838a7e5ec598", "revision": "98c7c094fca04b5c19c57bc8805b838a7e5ec598", "schema": "guavajam.asset-release-result.v1"}
   > ```

<a name="release-detail"></a>

The plan reported `applied: false` and named the reviewed tip, revision and one image. The record also confirmed that no release record had been written. The [release command](reference-command-assets-release.md) and [release records](contract-asset-custody.md) describe the authority checks.

<a name="anonymous"></a>

## Release and delivery

<a name="apply-example"></a>

7. I applied the release to the local gateway.

   Command:

   ```bash
   S3_ENV="$PRIVATE_READ" guavajam assets-release --revision "$REV" \
     --expected-tip "$TIP" --release-env "$RELEASE_ENV" \
     --ssh-allowed-signers "$SIGNERS" --apply
   ```

   Observed exit code `0` ([recorded run](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/assets/receipt.json)):

   Standard output:

   > ```text
   > {"applied": true, "assets": 1, "public_delivery_verified": true, "publication_tip": "98c7c094fca04b5c19c57bc8805b838a7e5ec598", "revision": "98c7c094fca04b5c19c57bc8805b838a7e5ec598", "schema": "guavajam.asset-release-result.v1"}
   > ```

<a name="delivery"></a>

The applied result reported `applied: true` and `public_delivery_verified: true`. An anonymous request returned `200` with the exact original PNG bytes and the accepted revision in its publication header. [Public verification](reference-command-verify-assets.md) describes the final check.

<a name="delivery-check"></a>

8. I checked the delivered image against its source reference.

   Command:

   ```bash
   guavajam verify-assets
   ```

   Observed exit code `0` ([recorded run](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/assets/receipt.json)):

   Standard output:

   > ```text
   > Verified source assets: 1 content-addressed HTTPS objects
   > ```

<a name="maintain"></a>

## Retained record

<a name="maintenance"></a>

The recording retains the source identities, file hashes and command results. The temporary service was removed. [Archiving and recovery](guide-preserve.md), [Native collection](reference-command-assets.md#gc-usage), [workflow requests](reference-command-asset-workflow.md), [maintenance policy](reference-command-asset-policy.md) and [gateway configuration](reference-command-gateway.md) describe separate operations. A release record is not undone by a later failure or by removing an image from the latest text.
