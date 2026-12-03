---
title: "Following a publication"
abstract: "Establish independent signer trust, select and retain a real work's accepted history, and understand later publication decisions."
metadata:
  Component: "guavajam"
  Basis: Authored
---

<a name="metadata"></a>

<a name="start"></a>

The local [first-work rehearsal](guide-compose.md) shows a publisher accepting an edition and a reader discovering it. Here the publisher and reader need not be on the same machine. This is the context for a real relationship, not a continuation that assumes you still have the rehearsal shell.

<a name="trust"></a>

## Obtain a work and its trust material

<a name="inputs"></a>

Enter the pinned tool shell through [Software and releases](guide-software.md#prerequisite), or [resume an existing setup](guide-software.md#resume). Check that Git, GuavaJam, pinned Pandoc and ssh-keygen are available. Obtain a public repository URL from the publisher and a separate SSH allowed-signers file from your own trust decision. Check the key identity through a channel you trust; copying a key out of candidate source is insufficient. For GPG, use the independently configured fingerprints and public keys instead.

<a name="setup"></a>

Choose a new local directory for the repository, and a separate location for trust and retained history. In the following Bash example, enter the actual repository URL and absolute path to your independently prepared policy when prompted. The temporary reader directory is new; record its path and keep the catalog independently when replacing the source checkout. Run the examples in the pinned Bash session in order; stop on an unexpected failure.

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

If this succeeds, the retained catalog contains the accepted sequence and the observed tip. The [native catalog reference](reference-command-catalog-export.md) specifies the actual arguments; [Catalog format](contract-catalog.md) explains what the record means. When the output already exists, it is the continuity baseline unless an explicit previous catalog is supplied. Do not discard it when replacing the cache. Discovery does not verify public delivery of assets.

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

If the ref is missing, fetch fails; do not proceed with stale cached history as if it were current. If the history rewinds, changes its accepted prefix or loses its previous tip from first-parent history, export rejects it and leaves the old checkpoint. A successful check does not establish that the remote has disclosed every edition.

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

This guide concerns text source and accepted history, not storage authority. Managed dependencies need the separate qualification and release sequence in [Publishing with external assets](guide-assets.md). For rendering and recovery, follow [Reading a work](guide-read.md) and [Preservation](guide-preserve.md).

<a name="limits"></a>

The exact command facts take precedence over the authored examples here. The real-remote path is an explained application of the local exercised journey, not a claimed live-provider test.
