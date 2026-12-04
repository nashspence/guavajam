---
title: "Checking a publication"
abstract: "Check the example publication from a separate reader copy and retain its accepted history."
metadata:
  type: guided workflow
  component: "guavajam"
  basis: authored
  os: ubuntu 24.04
  architecture: x86-64
  shell: bash
---

<a name="metadata"></a>

<a name="start"></a>

Check the two editions made in [Example publication](guide-compose.md) from a separate reader copy. You will retain a *catalog*, a record of accepted editions that later updates must preserve. The example uses a local repository and its disposable signing key.

<a name="trust"></a>

## Obtain a work and its trust material

<a name="inputs"></a>

Start in the checked tool shell from [Installation](guide-install.md#scope) or [Session setup](guide-resume.md#ready). Keep the absolute paths to the example's `field-notes` directory and `allowed-signers` file. The latter is a *signer policy*: it names the public key you chose to trust when you created the example. It stays outside the repository being checked. [Publisher trust and citations](contract-trust.md) explains how independent trust differs from copying a key supplied by an unfamiliar publisher.

<a name="setup"></a>

Run the commands in order in the same tool shell, stopping on unexpected failures. At the first prompt, enter the example's `field-notes` path; at the second, enter its `allowed-signers` path. The commands create a new reader directory. The [workflow record](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/publication/receipt.json) retains these commands, their responses and the selected source. Each completed command group returned exit code `0`.

<a name="clone"></a>

```sh
read -r -p 'Publication repository or URL: ' URL
read -r -p 'Absolute allowed-signers file: ' SIGNERS
LAB=$(mktemp -d)
WORK="$LAB/source"
CATALOG="$LAB/accepted.json"
git clone --single-branch --branch guavajam --no-tags "$URL" "$WORK"
```

<a name="catalog"></a>

## Establish and retain a baseline

<a name="export"></a>

```sh
guavajam catalog-export --repo "$WORK" --ref refs/remotes/origin/guavajam \
  --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"
```

<a name="interpret"></a>

The recorded export reported `2 publication(s)`. Inspect the catalog file: it records those editions in order and the *tip*, the last commit on the selected history. Keep this file as your checkpoint. Future exports to the same output check against it. The [catalog command](reference-command-catalog-export.md) gives the arguments; [Catalog format](contract-catalog.md) explains the record.

<a name="refresh"></a>

## Refresh without silently resetting continuity

<a name="fetch"></a>

Fetch the publication branch again, then export using the same catalog path. With the unchanged example, the recorded response began `Unchanged` and still reported two editions. Keep the previous catalog when you later check an update. A fetch changes the local candidate history; the export checks it against your checkpoint.

<a name="refresh-example"></a>

```sh
git -C "$WORK" fetch --no-tags origin \
   +refs/heads/guavajam:refs/remotes/origin/guavajam &&
guavajam catalog-export --repo "$WORK" --ref refs/remotes/origin/guavajam \
  --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"
```

<a name="continuity"></a>

The earlier [Example publication](guide-compose.md) also exercises rejection of an older history. The [publication contract](contract-publication.md) describes continuity and failure cases. Keep your checkpoint if an update fails; a successful check cannot establish that a publisher has shown you every edition.

<a name="verify"></a>

## Inspect a particular edition

<a name="choose"></a>

Select a revision from the accepted catalog, not a moving branch or an arbitrary signed draft. The following uses the most recent accepted edition in this retained catalog; it assumes at least one edition was discovered and that Python from the selected toolchain is available.

<a name="verify-example"></a>

```sh
REV=$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["editions"][-1]["revision"])' "$CATALOG")
guavajam publication-check --repo "$WORK" --revision "$REV" \
  --ssh-allowed-signers "$SIGNERS" --offline
```

<a name="verify-details"></a>

The recorded result identifies the second edition, its `observation` anchor and the message `Clarify the observation`. It checks the exact source and signature. This example has no external files. The [native publication-check declaration](reference-command-publication-check.md) and [trust and citation contract](contract-trust.md) describe passage selection, external-file checks and other inputs.

<a name="accept"></a>

## Publication decisions

<a name="principle"></a>

The reader's copy does not authorize publication. [Publication preparation](reference-command-publication-prepare.md), [incoming history checks](reference-command-check-publications.md) and [Publication history](contract-publication.md) describe the publisher's separate responsibilities.

<a name="delivery"></a>

This guide concerns text source and accepted history, not storage authority. Managed dependencies need the separate qualification and release sequence in [Publishing with external files](guide-assets.md). For rendering and recovery, follow [Website generation and search](guide-read.md) and [Archiving and recovery](guide-preserve.md).

<a name="limits"></a>

Keep the `WORK`, `SIGNERS`, `CATALOG` and `REV` values. They identify the source copy, external signer policy, retained history and checked edition used by the next workflows.
