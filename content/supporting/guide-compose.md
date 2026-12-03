---
title: Your first work
abstract: Publish a field note locally, read it independently, then verify that a correction preserves the accepted history.
metadata:
  Component: guavajam
  Basis: Authored
---

<a name="metadata"></a>



<a name="start"></a>

Write a field note. Give a reader a copy. Correct the note and see what the reader can still verify.

<a name="goal"></a>

- Two signed editions.
- A citation to the first observation.
- A retained catalog that rejects older history.

<a name="limits"></a>

**Scope:** a local rehearsal on Ubuntu or a comparable Bash environment. Internet access for installation; no hosting account, cloud storage or real signing key. Output examples are from the Ubuntu run; paths and commit IDs vary. For an existing installation, an install command may report no changes.

<a name="setup"></a>

## 1. Prepare your terminal

<a name="software"></a>

Check these tools in order. Install a missing tool using its linked instructions before continuing.

<a name="preflight"></a>

| Tool | Why you need it | Check |
| --- | --- | --- |
| [Bash](https://www.gnu.org/software/bash/) | Runs the command cells | `bash --version` |
| [Git](https://git-scm.com/install/) | Keeps source and signed history | `git --version` (2.34 or newer, with SSH signing) |
| [OpenSSH](https://www.openssh.com/) | Creates and verifies signing keys | `command -v ssh-keygen` (an executable path) |
| [mise](https://mise.jdx.dev/getting-started.html) | Selects the project's pinned tools | `mise --version` |

<a name="shell"></a>

Open a disposable Bash session. Run the cells in order; stop on an unexpected error.

<a name="open-shell"></a>

```sh
bash --noprofile --norc
```

<a name="selected"></a>

## 2. Obtain the software

<a name="selection"></a>

From the [reference manifest](../manuscript.md#software) or release evidence, obtain the exact reviewed software SHA (the manifest's `origin.revision`). Paste it at the prompt.

<a name="choose-code"></a>

```sh
read -r -p 'Exact reviewed software commit SHA: ' CODE
```

<a name="clone-context"></a>

Create a temporary destination; clone the software into it.

<a name="clone-code"></a>

```sh
SOFTWARE=$(mktemp -d)/guavajam
git clone https://github.com/nashspence/guavajam.git "$SOFTWARE"
```

<a name="clone-result"></a>

When the clone finishes, enter it and select the reviewed commit.

<a name="checkout-code"></a>

```sh
cd "$SOFTWARE"
git checkout --detach "$CODE"
```

<a name="checkout-result"></a>

Check the selected commit:

<a name="check-code"></a>

```sh
git rev-parse HEAD
```

<a name="commit-match"></a>

The printed SHA must match `CODE`. Review the source and configuration before trusting it.

<a name="toolchain"></a>

## 3. Install the tools, one at a time

<a name="pins"></a>

Read the checkout's pinned tool versions:

<a name="read-pins"></a>

```sh
cat mise.toml
```

<a name="pin-context"></a>

Only Python, uv and Pandoc are needed for this exercise. After reviewing the configuration, trust it and exclude Node (used by other workspace tooling) for this shell.

<a name="trust-config"></a>

```sh
mise trust
export MISE_DISABLE_TOOLS=node
```

<a name="trust-context"></a>

`mise trust` records a local trust decision. The environment assignment does not change `mise.toml`.

<a name="python"></a>

**Python** runs GuavaJam. Install it; locate the selected installation:

<a name="python-install"></a>

```sh
mise install python
mise where python
```

<a name="python-result"></a>

Installed path (example; `<mise>` is your mise data directory):

<a name="python-path"></a>

```text
<mise>/installs/python/3.12.12
```

<a name="uv"></a>

**uv** installs GuavaJam and its locked dependencies:

<a name="uv-install"></a>

```sh
mise install uv
mise where uv
```

<a name="uv-result"></a>

Example installation path:

<a name="uv-path"></a>

```text
<mise>/installs/uv/0.11.24
```

<a name="pandoc"></a>

**Pandoc** parses and validates the manuscript:

<a name="pandoc-install"></a>

```sh
mise install pandoc
mise where pandoc
```

<a name="pandoc-result"></a>

Example installation path:

<a name="pandoc-path"></a>

```text
<mise>/installs/pandoc/3.12.1
```

<a name="package"></a>

**GuavaJam.** Install the core package from this checkout:

<a name="install"></a>

```sh
mise exec -- uv sync --locked --package guavajam --no-dev
```

<a name="sync-explain"></a>

- `--locked` refuses changes to the dependency lock.
- `--package guavajam` selects the core.
- `--no-dev` omits development dependencies.

<a name="sync-result"></a>

Installation output (excerpt):

<a name="sync-output"></a>

```text
Using CPython 3.12.12 interpreter at: ...
Creating virtual environment at: .venv
...
 + guavajam==0.1.0 (from file://<SOFTWARE>)
```

<a name="enter-tools"></a>

Enter the pinned tool environment:

<a name="environment"></a>

```sh
export CODE SOFTWARE
export PATH="$SOFTWARE/.venv/bin:$PATH"
mise exec -- bash --noprofile --norc
```

<a name="env-explain"></a>

- Export the selected commit and checkout path.
- Add the installed entry point to `PATH`.
- Start a Bash session with the pinned tools.

<a name="check-tools"></a>

Confirm the installed command:

<a name="check-guavajam"></a>

```sh
command -v guavajam
guavajam --help
```

<a name="help-result"></a>

Expected start of the output:

<a name="help-output"></a>

```text
<SOFTWARE>/.venv/bin/guavajam
usage: guavajam COMMAND [arguments]
...
```

<a name="scope"></a>

This is an authored rehearsal; native-generated reference takes precedence for the declarations it covers. The following Bash cells match the trusted exercised fixture. Text blocks show output, not commands. In excerpts, angle-bracketed values vary and `...` omits lines. Silent commands return to the prompt. Here `<mise>` denotes your mise data directory.

<a name="lab"></a>

## 4. Make a private draft

<a name="lab-intro"></a>

Create a private temporary workspace. `set -eu` stops on errors or missing variables; `umask 077` restricts newly created files.

<a name="variables"></a>

```bash
set -eu
umask 077
LAB=$(mktemp -d)
printf '%s\n' "$LAB"
```

<a name="context"></a>

The printed path is `LAB`. It holds both repositories, the example key and the reader's files.

<a name="identity-intro"></a>

Use an example Git identity. Ignore your regular global and system Git configuration for this shell:

<a name="identity"></a>

```bash
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
export GIT_AUTHOR_NAME="Example Author" GIT_AUTHOR_EMAIL=author@example.invalid
export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME" GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"
```

<a name="identity-result"></a>

Silent. No persistent Git configuration is changed.

<a name="new-work"></a>

### Create the work

<a name="initial"></a>

Write the settings outside the new repository:

<a name="settings"></a>

```bash
WORK="$LAB/field-notes"
cat > "$LAB/work.env" <<EOF
GUAVAJAM_REPO=example/field-notes
GUAVAJAM_TITLE=Field Notes
GUAVAJAM_AUTHOR=Example Author
GUAVAJAM_LANGUAGE=en
GUAVAJAM_RIGHTS=all-rights-reserved
GUAVAJAM_TOOL_REF=$CODE
EOF
```

<a name="settings-result"></a>

- `WORK` is the destination.
- The title, author, language and rights describe the note.
- `GUAVAJAM_REPO` names the example; local mode creates no remote.
- `GUAVAJAM_TOOL_REF` pins the selected software.

<a name="init-action"></a>

Create the work with the [native initializer](reference-command-init.md#prerequisites):

<a name="initialize"></a>

```bash
guavajam init work --env "$LAB/work.env" --output "$WORK" --local
```

<a name="init-args"></a>

- `--env`: settings file.
- `--output`: new repository path.
- `--local`: no GitHub operations.

<a name="init-output"></a>

Output:

<a name="init-result"></a>

```text
Initialized repository: <LAB>/field-notes
Local-only bootstrap: no GitHub repository or secrets were created.
```

<a name="enter-action"></a>

Enter the repository; show its current branch:

<a name="enter"></a>

```bash
cd "$WORK"
git branch --show-current
```

<a name="branch-output"></a>

```text
guavajam
```

<a name="draft"></a>

The administrative commit is on `main`; `guavajam` is unborn. No edition exists yet.

<a name="composition"></a>

### Write a field note

<a name="manuscript"></a>

Replace the starter manuscript. The YAML front matter describes the work; the anchor identifies the observation. The quoted heredoc writes literal text.

<a name="write"></a>

```bash
cat > content/manuscript.md <<'EOF'
---
schema: guavajam.work.v1
title: Field Notes
author: Example Author
language: en
rights: all-rights-reserved
---

<a id="observation"></a>
## Observation

The tide was low.
EOF
```

<a name="write-result"></a>

Silent. One observation is now in `content/manuscript.md`.

<a name="stage-action"></a>

Stage the source; list tracked content:

<a name="stage"></a>

```bash
git add content
git ls-files content
```

<a name="stage-output"></a>

```text
content/manuscript.md
```

<a name="validate-action"></a>

Check it with the [native source validator](reference-command-validate-sources.md):

<a name="validate"></a>

```bash
guavajam validate-sources
```

<a name="validation"></a>

```text
Source policy passed: 1 tracked paths checked
```

<a name="commit-action"></a>

Create a draft branch, then make an unsigned commit:

<a name="draft-commit"></a>

```bash
git switch -c draft
git commit --no-gpg-sign -m "Record the observation"
```

<a name="commit-result"></a>

Expect a new `draft` branch and a root commit:

<a name="draft-commit-output"></a>

```text
Switched to a new branch 'draft'
[draft (root-commit) <short SHA>] Record the observation
 1 file changed, 12 insertions(+)
...
```

<a name="draft-id-intro"></a>

Save the full commit identity as `DRAFT`; print it:

<a name="draft-id"></a>

```bash
DRAFT=$(git rev-parse HEAD)
printf '%s\n' "$DRAFT"
```

<a name="draft-id-output"></a>

Output: a 40-character Git commit SHA.

<a name="prepare-action"></a>

[Prepare the exact draft](reference-command-publication-prepare.md). Preparation includes private asset qualification; text-only works need no storage credentials.

<a name="prepare"></a>

```bash
guavajam publication-prepare --revision "$DRAFT"
```

<a name="prepare-result"></a>

JSON output (excerpt):

<a name="prepare-output"></a>

```text
{
  "asset_origin": null,
  "assets": [],
  "assets_verified": true,
  ...
  "public_delivery_verified": false,
  ...
  "revision": "<DRAFT>"
}
```

<a name="prepare-meaning"></a>

No assets, signature or release. The note's truth remains unverified.

<a name="support"></a>

Further source reference: [work source](contract-work-source.md), [supporting documents](contract-supporting.md), [media](contract-media.md), [native declarations](reference-source-contract.md#facts), [resources](reference-command-resources.md).

<a name="accept"></a>

## 5. Accept the first edition

<a name="key"></a>

Create a disposable SSH key outside the repository:

<a name="key-command"></a>

```bash
ssh-keygen -q -t ed25519 -N '' -f "$LAB/publisher"
```

<a name="key-result"></a>

- `-q`: quiet.
- `-t ed25519`: key type.
- `-N ''`: no passphrase, for this rehearsal only.
- `-f`: external key path.
- Silent; `publisher` is private, `publisher.pub` is public. Never reuse this unprotected key.

<a name="config-action"></a>

Set local signing configuration:

<a name="config"></a>

```bash
git config --local gpg.format ssh
git config --local user.signingkey "$LAB/publisher"
```

<a name="config-meaning"></a>

First line: use SSH signatures. Second: select the private key. Both are silent.

<a name="sign-intro"></a>

Sign the unpublished draft (`-S`) by amending its commit. Never amend an accepted edition.

<a name="sign"></a>

```bash
git commit --amend -S -m "Publish the observation"
REV=$(git rev-parse HEAD)
printf '%s\n' "$REV"
```

<a name="sign-result"></a>

Git reports the amended commit; the final line is `REV`, its new full SHA.

<a name="select-history"></a>

Create the publication branch at `REV`; switch to it:

<a name="accepted-branch"></a>

```bash
git branch guavajam "$REV"
git switch guavajam
```

<a name="authorization"></a>

Expected: `Switched to branch 'guavajam'`. The edition is accepted locally, not uploaded.

<a name="verify"></a>

## 6. Become a reader

<a name="reader-intro"></a>

Clone into a separate reader repository:

<a name="reader"></a>

```bash
READER="$LAB/reader"
git clone --no-local --single-branch --branch guavajam --no-tags "$WORK" "$READER"
```

<a name="reader-result"></a>

- `--no-local`: Git transport, not shared local objects.
- `--single-branch --branch guavajam --no-tags`: only the publication branch.
- Output: `Cloning into '<LAB>/reader'...`.

<a name="trust"></a>

A real reader obtains the public key independently. Here, explicitly trust the example key you created:

<a name="policy"></a>

```bash
SIGNERS="$LAB/allowed-signers"
printf 'publisher namespaces="git" %s\n' "$(cat "$LAB/publisher.pub")" > "$SIGNERS"
```

<a name="policy-result"></a>

Silent. `SIGNERS` contains a principal, Git signing namespace and public key. The private key is not copied.

<a name="verify-intro"></a>

[Verify and cite the observation](reference-command-publication-check.md):

<a name="verify-command"></a>

```bash
guavajam publication-check --repo "$READER" --revision "$REV" \
  --ssh-allowed-signers "$SIGNERS" --anchor observation --offline > "$LAB/citation.json"
```

<a name="verify-args"></a>

| Option | Selects |
| --- | --- |
| `--repo` | The reader's copy |
| `--revision` | The first signed commit |
| `--ssh-allowed-signers` | The reader's external policy |
| `--anchor` | The explicit observation heading |
| `--offline` | Source and signature, not public delivery |

<a name="verify-result"></a>

`>` saves the JSON instead of printing it. Read it:

<a name="citation"></a>

```bash
cat "$LAB/citation.json"
```

<a name="citation-output"></a>

Output (excerpt):

<a name="citation-excerpt"></a>

```text
{
  "assets_verified": false,
  ...
  "citation": {
    "anchor": "observation",
    ...
    "revision": "<REV>",
    ...
  },
  ...
}
```

<a name="first-observation"></a>

This identifies source and passage, not acceptance on a history.

<a name="catalog-intro"></a>

[Discover the accepted history](reference-command-catalog-export.md), retaining a catalog outside the clone:

<a name="catalog"></a>

```bash
CATALOG="$LAB/accepted.json"
guavajam catalog-export --repo "$READER" --ref refs/remotes/origin/guavajam \
  --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"
```

<a name="catalog-args"></a>

`--ref` selects the reader's remote-tracking branch; `--output` selects the retained checkpoint.

<a name="catalog-output"></a>

```text
Wrote <LAB>/accepted.json for 1 publication(s) at <REV>
```

<a name="catalog-inspect"></a>

Inspect the saved record:

<a name="first-catalog"></a>

```bash
cat "$CATALOG"
```

<a name="catalog-excerpt"></a>

One edition; its revision and the tip both match `REV`. Keep this baseline. See [catalog format](contract-catalog.md) and [publisher trust and citations](contract-trust.md).

<a name="revise"></a>

## 7. Correct the note

<a name="change"></a>

Return to the publisher. Append (`>>`) a clarification:

<a name="edit"></a>

```bash
cd "$WORK"
printf '\nThe observation was made from the shore.\n' >> content/manuscript.md
```

<a name="edit-result"></a>

Silent. No new edition yet.

<a name="validate-again"></a>

Stage and validate:

<a name="revalidate"></a>

```bash
git add content
guavajam validate-sources
```

<a name="revalidate-output"></a>

```text
Source policy passed: 1 tracked paths checked
```

<a name="publish-change"></a>

Sign a new commit; save and print `NEXT`:

<a name="next"></a>

```bash
git commit -S -m "Clarify the observation"
NEXT=$(git rev-parse HEAD)
printf '%s\n' "$NEXT"
```

<a name="revision-result"></a>

Git reports `Clarify the observation` and a new full SHA.

<a name="fetch-intro"></a>

Fetch into the reader's repository (`git -C`). The refspec updates its remote-tracking branch, not its checked-out files:

<a name="fetch"></a>

```bash
git -C "$READER" fetch origin refs/heads/guavajam:refs/remotes/origin/guavajam
```

<a name="fetch-result"></a>

Expected update:

<a name="fetch-output"></a>

```text
From <LAB>/field-notes
   <old short SHA>..<new short SHA>  guavajam   -> origin/guavajam
```

<a name="update-intro"></a>

Repeat catalog export. The existing file is the continuity baseline:

<a name="update-catalog"></a>

```bash
guavajam catalog-export --repo "$READER" --ref refs/remotes/origin/guavajam \
  --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"
```

<a name="update-output"></a>

```text
Wrote <LAB>/accepted.json for 2 publication(s) at <NEXT>
```

<a name="inspect-two"></a>

Inspect the catalog again:

<a name="updated-catalog"></a>

```bash
cat "$CATALOG"
```

<a name="checkpoint"></a>

Two editions, in order: `REV`, then `NEXT`. The tip is `NEXT`. The earlier citation still names `REV`.

<a name="continuity"></a>

## 8. Try returning to older history

<a name="challenge"></a>

Save a copy of the checkpoint before deliberately attempting a rollback:

<a name="retain"></a>

```bash
cp "$CATALOG" "$LAB/retained-copy.json"
```

<a name="copy-result"></a>

Silent.

<a name="rollback-intro"></a>

Ask for the first commit as history. The `if` permits this intended failure; an unexpected success stops the exercise.

<a name="reject"></a>

```bash
if guavajam catalog-export --repo "$READER" --ref "$REV" \
    --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"; then
  echo "Unexpected acceptance of an earlier history" >&2
  exit 1
fi
```

<a name="rollback-output"></a>

```text
Catalog export failed: discovery: accepted revision must remain on the first-parent history
```

<a name="rollback-meaning"></a>

A valid old edition cannot replace the retained history. Compare the two files:

<a name="unchanged"></a>

```bash
cmp "$CATALOG" "$LAB/retained-copy.json"
printf '%s\n' 'Rollback refused; checkpoint unchanged.'
```

<a name="final-output"></a>

```text
Rollback refused; checkpoint unchanged.
```

<a name="interpretation"></a>

`cmp` is silent on equality. The final line is the fixture's confirmation. Native tests also assert both edition identities and the first citation.

<a name="end"></a>

Keep `LAB` to inspect, or discard it and its example key when finished. Exit both dedicated shells.

<a name="continue"></a>

Next: [follow a real publication](guide-publish.md), [add external assets](guide-assets.md), or [preserve an edition](guide-preserve.md). See [publication history](contract-publication.md) and [software and releases](guide-software.md) for the exact model and applicability.
