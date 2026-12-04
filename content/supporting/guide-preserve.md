---
title: "Archiving and recovery"
abstract: "Keep an exact accepted edition and its required dependencies, then verify recovery without the original publisher or site."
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

Keep the second edition from [Checking a publication](guide-publish.md) so you can check its source again without the original repository or website. You will create an archive, then check it from outside the source repository. Keep the exact commit ID and external signer policy separately from the archive.

<a name="materials"></a>

Start in the checked tool shell from [Installation](guide-install.md#scope) or [Session setup](guide-resume.md#ready). Enter the reader workflow's `WORK`, `REV` and `SIGNERS` values when prompted. The source is a Git *worktree*, a checkout with files and the complete signed history. This example has no external files. The [workflow record](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/publication/receipt.json) retains the commands and a recovery check with the source checkout made unavailable.

<a name="export"></a>

```sh
read -r -p 'Source repository: ' WORK
read -r -p 'Full accepted edition SHA: ' REV
read -r -p 'External allowed-signers file: ' SIGNERS
ARCHIVE=$(mktemp -d)/edition-archive
(cd "$WORK" && guavajam archive export --revision "$REV" \
  --directory "$ARCHIVE" --ssh-allowed-signers "$SIGNERS")
```

<a name="meaning"></a>

The recorded export returned exit code `0` and printed `Verified source archive dependencies: 0`. Inspect the archive directory. It contains a Git *bundle*, a portable file holding source history, and an inventory. The zero refers to this edition's lack of external files. Keep the complete archive, expected `REV`, external signer policy and independent catalog. The [native archive reference](reference-command-archive.md) and [archive format](contract-archive.md) describe the files and the handling of managed dependencies.

<a name="check"></a>

## Recover in isolation

<a name="check-example"></a>

The checker uses the archive and independently retained revision and policy, not the original source repository. Once export has succeeded, run it from outside the source.

<a name="check-code"></a>

```sh
cd "$(dirname "$ARCHIVE")"
guavajam archive check --revision "$REV" --directory "$ARCHIVE" \
  --ssh-allowed-signers "$SIGNERS"
```

<a name="conclusion"></a>

The recorded check returned exit code `0` and printed `Verified source archive dependencies: 0`. A further check succeeded while the original source checkout was unavailable. These observations cover this text-only archive. They do not establish that nothing newer has been published; [Catalog format](contract-catalog.md) describes the separate history record.
