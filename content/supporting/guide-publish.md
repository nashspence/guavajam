---
title: "Checking a publication"
abstract: "A separate reader copy and the accepted history of the two example editions."
metadata:
  type: workflow
  component: "guavajam"
  basis: authored
  architecture: "x86-64"
  os: "ubuntu 24.04"
  shell: "dash"
---

<a name="metadata"></a>

<a name="start"></a>

I used a coding agent to check the two editions made in [Example publication](guide-compose.md) from a separate reader copy. The local exercise retained a *catalog*, a record of accepted editions that later updates must preserve.

<a name="trust"></a>

## Source and trust

<a name="inputs"></a>

I continued the separate Ubuntu 24.04/dash publication exercise with its local `field-notes` repository and external `allowed-signers` file. A *signer policy* names the public keys selected for trust. [Publisher trust and citations](contract-trust.md) distinguishes independent trust from a key supplied by the work.

<a name="setup"></a>

The [record](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json) retains the grouped commands, input identities, responses and selected source. The prompts received the example's repository and signer-policy paths. The groups were recorded separately; their exit codes describe each completed group.

<a name="clone"></a>

1. I made a separate reader copy.

   ```sh
   printf '%s' 'Publication repository or URL: ' >&2
   IFS= read -r URL
   printf '%s' 'Absolute allowed-signers file: ' >&2
   IFS= read -r SIGNERS
   LAB=$(mktemp -d)
   WORK="$LAB/source"
   CATALOG="$LAB/accepted.json"
   git clone --single-branch --branch guavajam --no-tags "$URL" "$WORK"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   Standard error excerpt:

   > ```text
   > Publication repository or URL: Absolute allowed-signers file: Cloning into '/tmp/tmp.E0gHeQZ4ol/source'...
   > done.
   > ```

<a name="catalog"></a>

## Accepted history

<a name="export"></a>

1. I exported the accepted catalog.

   ```sh
   guavajam catalog-export --repo "$WORK" --ref refs/remotes/origin/guavajam \
     --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   Standard output excerpt:

   > ```text
   > Wrote /tmp/tmp.E0gHeQZ4ol/accepted.json for 2 publication(s) at 57a13b9931941dc02c3ee6e4f381082726c3fcd0
   > ```

<a name="interpret"></a>

The catalog contained two editions in order and the *tip*, the last commit on the selected history. It became the retained checkpoint. The [catalog command](reference-command-catalog-export.md) and [Catalog format](contract-catalog.md) describe the record.

<a name="refresh"></a>

## History refresh

<a name="fetch"></a>

The same catalog path was used for a second fetch and export. The source history was unchanged.

<a name="refresh-example"></a>

1. I fetched and exported again against the same catalog.

   ```sh
   git -C "$WORK" fetch --no-tags origin \
      +refs/heads/guavajam:refs/remotes/origin/guavajam &&
   guavajam catalog-export --repo "$WORK" --ref refs/remotes/origin/guavajam \
     --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   Standard output excerpt:

   > ```text
   > Unchanged /tmp/tmp.E0gHeQZ4ol/accepted.json for 2 publication(s) at 57a13b9931941dc02c3ee6e4f381082726c3fcd0
   > ```

<a name="continuity"></a>

[Example publication](guide-compose.md) also records rejection of older history. The [publication spec](contract-publication.md) describes continuity and failure cases. A successful check does not establish that a publisher has shown every edition.

<a name="verify"></a>

## Edition verification

<a name="choose"></a>

The selected revision was the second accepted edition in the retained catalog.

<a name="verify-example"></a>

1. I checked the selected edition and signature.

   ```sh
   REV=$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["editions"][-1]["revision"])' "$CATALOG")
   guavajam publication-check --repo "$WORK" --revision "$REV" \
     --ssh-allowed-signers "$SIGNERS" --offline
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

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
   >     "recommended_string": "Example Author. Field Notes. 2026-12-05.\nGit commit 57a13b9931941dc02c3ee6e4f381082726c3fcd0 · content/manuscript.md",
   > ...
   >   "schema": "guavajam.source-citation.v1",
   >   "signer": "external-ssh-allowed-signers",
   >   "tree": "c252da7a7deae8588a51360533be503df0f91ae6"
   > }
   > ```

<a name="verify-details"></a>

The result identified the second edition, the `observation` anchor and the message `Clarify the observation`. It checked the source and signature. The work had no external files. The [publication-check declaration](reference-command-publication-check.md) and [trust and citation spec](contract-trust.md) describe passage selection and external-file checks.

<a name="accept"></a>

## Publication authority

<a name="principle"></a>

The reader copy did not authorize publication. [Publication preparation](reference-command-publication-prepare.md), [incoming history checks](reference-command-check-publications.md) and [Publication history](contract-publication.md) describe the publisher's separate operations.

<a name="delivery"></a>

This record concerns text source and accepted history. Related workflows: [Publishing with external files](guide-assets.md), [Website generation and search](guide-read.md) and [Archiving and recovery](guide-preserve.md).

<a name="limits"></a>

`WORK`, `SIGNERS`, `CATALOG` and `REV` named the source copy, external signer policy, retained history and checked edition used in the recorded reading and archive exercises.
