---
title: "Checking a publication"
abstract: "A separate reader copy and the accepted history of the two example editions."
metadata:
  type: workflow
  component: "guavajam"
  basis: authored
  os: ubuntu 24.04
  architecture: x86-64
  shell: bash
---

<a name="metadata"></a>

<a name="start"></a>

I used a coding agent to check the two editions made in [Example publication](guide-compose.md) from a separate reader copy. The local exercise retained a *catalog*, a record of accepted editions that later updates must preserve.

<a name="trust"></a>

## Source and trust

<a name="inputs"></a>

The exercise used the tool environment described by [Installation](guide-install.md#scope) and [Session setup](guide-resume.md#ready), the local `field-notes` repository and its external `allowed-signers` file. A *signer policy* names the public keys selected for trust. [Publisher trust and citations](contract-trust.md) describes the distinction between independent trust and a key supplied by the work.

<a name="setup"></a>

The [record](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/publication/receipt.json) retains the grouped commands, input identities, responses and selected source. The prompts received the example's repository and signer-policy paths. The groups were recorded separately; their exit codes describe each completed group.

<a name="clone"></a>

1. I made a separate reader copy.

   Command:

   ```bash
   read -r -p 'Publication repository or URL: ' URL
   read -r -p 'Absolute allowed-signers file: ' SIGNERS
   LAB=$(mktemp -d)
   WORK="$LAB/source"
   CATALOG="$LAB/accepted.json"
   git clone --single-branch --branch guavajam --no-tags "$URL" "$WORK"
   ```

   Observed exit code `0` ([recorded run](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/publication/receipt.json)):

   Standard error:

   > ```text
   > Cloning into '/tmp/tmp.h8GwVTrdNs/source'...
   > done.
   > ```

<a name="catalog"></a>

## Accepted history

<a name="export"></a>

2. I exported the accepted catalog.

   Command:

   ```bash
   guavajam catalog-export --repo "$WORK" --ref refs/remotes/origin/guavajam \
     --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"
   ```

   Observed exit code `0` ([recorded run](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/publication/receipt.json)):

   Standard output:

   > ```text
   > Wrote /tmp/tmp.h8GwVTrdNs/accepted.json for 2 publication(s) at 574ebff17b58e34819fffe9f7158d56be6b9b578
   > ```

<a name="interpret"></a>

The catalog contained two editions in order and the *tip*, the last commit on the selected history. It became the retained checkpoint. The [catalog command](reference-command-catalog-export.md) and [Catalog format](contract-catalog.md) describe the record.

<a name="refresh"></a>

## Refresh

<a name="fetch"></a>

The same catalog path was used for a second fetch and export. The source history was unchanged.

<a name="refresh-example"></a>

3. I fetched and exported again against the same catalog.

   Command:

   ```bash
   git -C "$WORK" fetch --no-tags origin \
      +refs/heads/guavajam:refs/remotes/origin/guavajam &&
   guavajam catalog-export --repo "$WORK" --ref refs/remotes/origin/guavajam \
     --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"
   ```

   Observed exit code `0` ([recorded run](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/publication/receipt.json)):

   Standard output:

   > ```text
   > Unchanged /tmp/tmp.h8GwVTrdNs/accepted.json for 2 publication(s) at 574ebff17b58e34819fffe9f7158d56be6b9b578
   > ```

<a name="continuity"></a>

[Example publication](guide-compose.md) also records rejection of older history. The [publication specification](contract-publication.md) describes continuity and failure cases. A successful check does not establish that a publisher has shown every edition.

<a name="verify"></a>

## Edition verification

<a name="choose"></a>

The selected revision was the second accepted edition in the retained catalog.

<a name="verify-example"></a>

4. I checked the selected edition and signature.

   Command:

   ```bash
   REV=$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["editions"][-1]["revision"])' "$CATALOG")
   guavajam publication-check --repo "$WORK" --revision "$REV" \
     --ssh-allowed-signers "$SIGNERS" --offline
   ```

   Observed exit code `0` ([recorded run](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/publication/receipt.json)):

   Standard output excerpt:

   > ```text
   > {
   >   "anchors": [
   >     "observation"
   >   ],
   >   "assets_verified": false,
   >   "citation": {
   >     "hash_algorithm": "sha1",
   >     "manuscript": "content/manuscript.md",
   >     "recommended_string": "Example Author. Field Notes. 2026-12-04.\nGit commit 574ebff17b58e34819fffe9f7158d56be6b9b578 · content/manuscript.md",
   >     "revision": "574ebff17b58e34819fffe9f7158d56be6b9b578",
   >     "schema": "guavajam.source-citation.v1"
   >   },
   >   "citation_facts": {
   > ...
   >   "manuscript": "content/manuscript.md",
   >   "media": [],
   >   "media_verified": true,
   >   "message": "Clarify the observation\n",
   >   "published": "2026-12-04",
   >   "revision": "574ebff17b58e34819fffe9f7158d56be6b9b578",
   >   "schema": "guavajam.source-citation.v1",
   >   "signer": "external-ssh-allowed-signers",
   >   "tree": "c252da7a7deae8588a51360533be503df0f91ae6"
   > }
   > ```

<a name="verify-details"></a>

The result identified the second edition, the `observation` anchor and the message `Clarify the observation`. It checked the source and signature. The work had no external files. The [publication-check declaration](reference-command-publication-check.md) and [trust and citation specification](contract-trust.md) describe passage selection and external-file checks.

<a name="accept"></a>

## Publication authority

<a name="principle"></a>

The reader copy did not authorize publication. [Publication preparation](reference-command-publication-prepare.md), [incoming history checks](reference-command-check-publications.md) and [Publication history](contract-publication.md) describe the publisher's separate operations.

<a name="delivery"></a>

This record concerns text source and accepted history. Related workflows: [Publishing with external files](guide-assets.md), [Website generation and search](guide-read.md) and [Archiving and recovery](guide-preserve.md).

<a name="limits"></a>

`WORK`, `SIGNERS`, `CATALOG` and `REV` named the source copy, external signer policy, retained history and checked edition used in the recorded reading and archive exercises.
