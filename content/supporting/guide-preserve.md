---
title: "Archiving and recovery"
abstract: "An archive of the second local edition and its independent recovery check."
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

I used a coding agent to export the second edition from [Checking a publication](guide-publish.md) and check its recovery outside the original source repository. The exercise kept its commit ID and external signer policy separate from the archive.

<a name="materials"></a>

The exercise used the environment described in [Installation](guide-install.md#scope) and [Session setup](guide-resume.md#ready) and the reader's `WORK`, `REV` and `SIGNERS`. The source was a Git *worktree*, a checkout containing files and signed history. The edition had no external files. The [record](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/publication/receipt.json) contains both command groups and the recovery check.

<a name="export"></a>

1. I exported the checked edition to a separate archive directory.

   Command:

   ```bash
   read -r -p 'Source repository: ' WORK
   read -r -p 'Full accepted edition SHA: ' REV
   read -r -p 'External allowed-signers file: ' SIGNERS
   ARCHIVE=$(mktemp -d)/edition-archive
   (cd "$WORK" && guavajam archive export --revision "$REV" \
     --directory "$ARCHIVE" --ssh-allowed-signers "$SIGNERS")
   ```

   Observed exit code `0` ([recorded run](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/publication/receipt.json)):

   Standard output:

   > ```text
   > Verified source archive dependencies: 0
   > ```

<a name="meaning"></a>

The archive contained a Git *bundle*, a portable file holding source history, and an inventory. Zero dependencies referred to this edition's lack of external files. The [archive command](reference-command-archive.md) and [archive format](contract-archive.md) describe the files and managed dependencies.

<a name="check"></a>

## Recovery

<a name="check-example"></a>

The next command group used the archive and independently retained revision and policy from outside the source repository.

<a name="check-code"></a>

2. I checked the archive from outside the source repository.

   Command:

   ```bash
   cd "$(dirname "$ARCHIVE")"
   guavajam archive check --revision "$REV" --directory "$ARCHIVE" \
     --ssh-allowed-signers "$SIGNERS"
   ```

   Observed exit code `0` ([recorded run](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/publication/receipt.json)):

   Standard output:

   > ```text
   > Verified source archive dependencies: 0
   > ```

<a name="conclusion"></a>

The agent repeated the check with the original source checkout unavailable. It again returned exit code `0` and verified zero dependencies. These observations concern this text-only archive. [Catalog format](contract-catalog.md) describes the separate history record; recovery does not establish whether newer editions exist.
