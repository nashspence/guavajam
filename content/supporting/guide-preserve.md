---
title: "Preserve and recover an edition"
abstract: "Keep an exact accepted edition and its required dependencies, then verify recovery without the original publisher or site."
metadata:
  type: guided workflow
  component: "guavajam"
  basis: authored
---

<a name="metadata"></a>

<a name="start"></a>

Keep an edition so you can check its source again without the original publisher or website. Start with an edition you independently accepted in [Follow a publication](guide-publish.md) or the [first-work example](guide-compose.md). You will create an archive, then check it from outside the source repository. Keep the edition’s exact commit ID and your public-key policy separately from the archive. A saved web page is useful for reading; this workflow also preserves the source evidence.

<a name="materials"></a>

Start in the checked tool shell from [Install GuavaJam](guide-install.md#scope) or [Return to your installed tools](guide-resume.md#ready). Export needs a local Git *worktree*, a checkout with files and the complete signed source history, plus access to any public managed files used by the edition. Enter the actual absolute source path, expected full edition ID and external signer-policy path. The commands choose a new archive location outside the repository. Keep the policy outside that archive.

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

Inspect the new archive directory after export succeeds. It contains a Git *bundle*, a portable file holding source history, an inventory and copies of the edition’s managed files. A text-only work has no managed files to copy. Ordinary external links are not automatically preserved. Retain the complete archive, the expected REV, external trust and (when needed for continuity) your independent catalog. See the [native archive reference](reference-command-archive.md) and [archive format](contract-archive.md).

<a name="check"></a>

## Recover in isolation

<a name="check-example"></a>

The checker uses the archive and independently retained revision and policy, not the original source repository. Once export has succeeded, run it from outside the source. You may move the archive and change ARCHIVE to its new actual path before checking.

<a name="check-code"></a>

```sh
cd "$(dirname "$ARCHIVE")"
guavajam archive check --revision "$REV" --directory "$ARCHIVE" \
  --ssh-allowed-signers "$SIGNERS"
```

<a name="conclusion"></a>

A successful check verifies the restored history, exact signed source, inventory and saved file bytes. Retain the archive and independent identity and trust records, then try the check again from the storage location you intend to rely on. The check cannot show that nothing newer has been published; [Catalog format](contract-catalog.md) describes the separate history record. This is an illustrative workflow. Your own recovery attempt supplies evidence about the copy you actually kept.
