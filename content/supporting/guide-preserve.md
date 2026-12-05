---
title: "Archiving and recovery"
abstract: "An archive of the second local edition and its independent recovery check."
metadata:
  type: workflow
  component: "guavajam"
  basis: authored
  architecture: "x86-64"
  os: "ubuntu 24.04"
  shell: "dash"
---

<a name="metadata"></a>

<a name="workflow-introduction"></a>

## Introduction

<a name="start"></a>

I used a coding agent to export the second edition from [Checking a publication](guide-publish.md) and check its recovery outside the original source repository.

<a name="workflow-archive-export"></a>

## Archive export

<a name="materials"></a>

I used the reader's `WORK`, `REV` and `SIGNERS`. The edition had no external files. I retained its commit ID and external signer policy separately from the archive.

<a name="export"></a>

1. I exported the checked edition to a separate archive directory.

   ```sh
   printf '%s' 'Source repository: ' >&2
   IFS= read -r WORK
   printf '%s' 'Full accepted edition SHA: ' >&2
   IFS= read -r REV
   printf '%s' 'External allowed-signers file: ' >&2
   IFS= read -r SIGNERS
   ARCHIVE=$(mktemp -d)/edition-archive
   (cd "$WORK" && guavajam archive export --revision "$REV" \
     --directory "$ARCHIVE" --ssh-allowed-signers "$SIGNERS")
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   Standard output excerpt:

   > ```text
   > Verified source archive dependencies: 0
   > ```

   Standard error excerpt:

   > ```text
   > Source repository: Full accepted edition SHA: External allowed-signers file:
   > ```

<a name="meaning"></a>

The archive contained a Git *bundle*, a portable file holding source history, and an inventory. Zero dependencies referred to this edition's lack of external files. The [archive command](reference-command-archive.md) and [archive format](contract-archive.md) describe the files and managed dependencies.

<a name="check"></a>

## Recovery

<a name="check-example"></a>

The next command group used the archive and independently retained revision and policy from outside the source repository.

<a name="check-code"></a>

1. I checked the archive from outside the source repository.

   ```sh
   cd "$(dirname "$ARCHIVE")"
   guavajam archive check --revision "$REV" --directory "$ARCHIVE" \
     --ssh-allowed-signers "$SIGNERS"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   Standard output excerpt:

   > ```text
   > Verified source archive dependencies: 0
   > ```

<a name="finish"></a>

## Conclusion

<a name="workflow-conclusion"></a>

I exported the edition and successfully checked the archive again with the original source repository unavailable. The archive contained the text source and its history, with no external file dependencies.
