---
title: "Preserving and recovering works"
abstract: "Keep an exact accepted edition and its required dependencies, then verify recovery without the original publisher or site."
metadata:
  Component: "guavajam"
  Basis: Authored
---

<a name="metadata"></a>

<a name="start"></a>

Choose an edition you have independently accepted in [Following a publication](guide-publish.md) or the [first-work rehearsal](guide-compose.md). Preserve its exact commit identity and the public verification policy independently from the archive. A local copy of rendered HTML is useful for reading, but does not retain all of the evidence required to examine the source again.

<a name="materials"></a>

Enter the pinned tool shell using [Software and releases](guide-software.md#prerequisite), or [resume it](guide-software.md#resume). Check that GuavaJam, Git, pinned Pandoc and ssh-keygen are available. Export needs a non-bare local Git worktree containing the full signed edition, accessible public managed dependencies (if any), and a new destination outside the repository. For this illustrative Bash session, enter the actual absolute source path, expected full edition SHA and external policy; the temporary parent will hold the new archive. The policy must remain outside the archive.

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

Export creates a Git bundle, an inventory, and saved referenced managed objects. With a text-only work the dependency count is zero. Ordinary external links are not automatically preserved. Retain the complete archive, the expected REV, external trust and (when needed for continuity) your independent catalog. See the [native archive reference](reference-command-archive.md) and [archive format](contract-archive.md).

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

A successful check verifies the restored Git objects, exact signed source, inventory and saved dependency bytes. It does not prove that nothing newer has been published; [Catalog format](contract-catalog.md) describes the separate retained history. This is an illustrative workflow; use the native archive tests and a rehearsal against your own preserved copy rather than treating an example as a proof of recoverability.
