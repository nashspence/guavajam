---
title: "Checking a publication"
abstract: "Establish independent signer trust, select and retain a real work's accepted history, and understand later publication decisions."
metadata:
  type: guided workflow
  component: "guavajam"
  basis: authored
---

<a name="metadata"></a>

<a name="start"></a>

Follow a publisher’s work from your own computer. You will keep a local copy, choose whose signatures you trust, and retain a *catalog*, a record of accepted editions that later updates must preserve. The [first-work example](guide-compose.md) lets you try those ideas locally before following someone else’s repository.

<a name="trust"></a>

## Obtain a work and its trust material

<a name="inputs"></a>

Start in the checked tool shell from [Installation](guide-install.md#scope) or [Session setup](guide-resume.md#ready). Obtain the publisher’s public repository URL and an external SSH allowed-signers file: a *signer policy* that names the public keys you choose to trust. Check each key’s identity through a channel you trust. Copying a key from the candidate work alone cannot establish who owns it. This example uses SSH signatures; GPG signatures instead need independently chosen fingerprints and public keys.

<a name="setup"></a>

Choose a new local directory for the source and keep the signer policy outside it. The commands below ask for the actual URL and the absolute path to your policy. They create a temporary reader directory; keep its path and retain the catalog when replacing the source copy. Run the examples in order in the same tool shell, stopping on unexpected failures. The examples describe the required results; they are not a recorded session with your publisher.

<a name="clone"></a>

```sh
read -r -p 'Public HTTPS repository URL: ' URL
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

After a successful export, inspect the catalog file. It records the accepted editions in order and the observed *tip*, the last commit on the selected history. The [catalog command](reference-command-catalog-export.md) gives the arguments; [Catalog format](contract-catalog.md) explains the record. Keep this file as your checkpoint. Future exports to the same output check against it unless you explicitly supply another previous catalog. This step checks source history; it does not check delivery of external files.

<a name="refresh"></a>

## Refresh without silently resetting continuity

<a name="fetch"></a>

On a subsequent visit in this reader context, fetch the publication branch into the local reader repository, then export using the same output. A fetch can change the local candidate ref but must not erase the independently retained checkpoint. A forced update of that local cache is not acceptance.

<a name="refresh-example"></a>

```sh
git -C "$WORK" fetch --no-tags origin \
   +refs/heads/guavajam:refs/remotes/origin/guavajam &&
guavajam catalog-export --repo "$WORK" --ref refs/remotes/origin/guavajam \
  --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"
```

<a name="continuity"></a>

If the publication branch is missing, fetching fails. Keep your checkpoint and investigate instead of treating the old local copy as a fresh observation. Export also rejects a history that removes or changes previously accepted editions. It follows *first-parent history*, the line obtained by taking the first parent at each merge, so moving an old edition to a side branch is not enough. A successful check still cannot establish that the publisher has shown you every edition.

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

The result verifies exact source and signature. Use --document and --anchor for a specific reviewed passage; omit --offline only when referenced public assets should also be checked. The [native publication-check declaration](reference-command-publication-check.md) and [trust and citation contract](contract-trust.md) describe the inputs and limits.

<a name="accept"></a>

## If you maintain the publisher's history

<a name="principle"></a>

Work in your own authoring checkout, not the reader's clone. Review and prepare a committed draft, integrate with a trusted signed commit on the selected first-parent publication branch, and never amend an accepted edition. A signed merge accepts its integrated content once; a fast-forward may accept multiple signed changes. Native [publication preparation](reference-command-publication-prepare.md) and [incoming history checks](reference-command-check-publications.md) have different responsibilities; the latter requires the operator's externally supplied policy and base when auditing incoming changes. See [Publication history](contract-publication.md).

<a name="delivery"></a>

This guide concerns text source and accepted history, not storage authority. Managed dependencies need the separate qualification and release sequence in [Publishing with external files](guide-assets.md). For rendering and recovery, follow [Website generation and search](guide-read.md) and [Archiving and recovery](guide-preserve.md).

<a name="limits"></a>

You now have a source copy, an independently chosen signer policy and a catalog that later updates must preserve. Keep all three for the next visit. This guide applies the exercised local journey to a real publisher; its commands have not been recorded against your remote service. Use the linked contract elements to check the exact command inputs and behavior.
