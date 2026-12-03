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

You will finish with:

- Two signed editions of a small work.
- A citation to the first observation.
- A retained catalog that rejects a return to older history.

<a name="limits"></a>

This is a local rehearsal, not an online publication. No GitHub account, cloud storage, or real publisher key is needed. Internet access is needed to obtain the software and its dependencies. The exercised environment is Ubuntu with Bash; other Linux and macOS environments may differ.

<a name="setup"></a>

## 1. Prepare your terminal

<a name="software"></a>

Start with these tools. Check them in order; if one is missing, install it before continuing.

<a name="preflight"></a>

| Tool | Why you need it | Check |
| --- | --- | --- |
| [Bash](https://www.gnu.org/software/bash/) | Runs the command cells | `bash --version` |
| [Git](https://git-scm.com/install/) | Keeps source and signed history | `git --version` (2.34 or newer, with SSH signing) |
| [OpenSSH](https://www.openssh.com/) | Creates and verifies signing keys | `command -v ssh-keygen` (an executable path) |
| [mise](https://mise.jdx.dev/getting-started.html) | Selects the project's pinned tools | `mise --version` |

<a name="shell"></a>

Open a separate Bash session. Keep it open throughout the guide, including the dedicated tool session below. If a command fails unexpectedly, stop before copying the next cell.

<a name="open-shell"></a>

```sh
bash --noprofile --norc
```

<a name="selected"></a>

## 2. Obtain the software

<a name="selection"></a>

Select the full software commit from your release evidence or the `origin.revision` in this work's [reference manifest](../manuscript.md#software). The [native distribution reference](reference-distributions.md#versions) describes the corresponding version. At the prompt, paste the full reviewed SHA, not a branch name.

<a name="choose-code"></a>

```sh
read -r -p 'Exact reviewed software commit SHA: ' CODE
```

<a name="clone-context"></a>

Choose a new temporary directory for the software. `SOFTWARE` holds its path; `git clone` obtains the repository there.

<a name="clone-code"></a>

```sh
SOFTWARE=$(mktemp -d)/guavajam
git clone https://github.com/nashspence/guavajam.git "$SOFTWARE"
```

<a name="clone-result"></a>

Expect clone progress followed by a return to the prompt. Enter the checkout and select the exact commit:

<a name="checkout-code"></a>

```sh
cd "$SOFTWARE"
git checkout --detach "$CODE"
```

<a name="checkout-result"></a>

Verify that the checked-out commit matches the one you selected:

<a name="check-code"></a>

```sh
git rev-parse HEAD
```

<a name="commit-match"></a>

The printed 40-character SHA must match `CODE`. Review the selected source and configuration before executing its tools.

<a name="toolchain"></a>

## 3. Install the tools, one at a time

<a name="pins"></a>

GuavaJam records its tool versions in `mise.toml`. Read that file:

<a name="read-pins"></a>

```sh
cat mise.toml
```

<a name="pin-context"></a>

The entries select Python, uv, Pandoc and Node. Node is for the wider workspace, not this text-only exercise. You will install the first three here. Trust the configuration only after you have reviewed it; mise records that decision on your machine.

<a name="trust-config"></a>

```sh
mise trust
export MISE_DISABLE_TOOLS=node
```

<a name="trust-context"></a>

The second line excludes Node from this shell's tool selection; it does not edit the project configuration.

<a name="python"></a>

**Python — the language GuavaJam runs in.** Install the version requested by the checkout.

<a name="python-install"></a>

```sh
mise install python
mise where python
```

<a name="python-result"></a>

The second command prints the installed tool directory, ending in the requested Python version. Installation may report that the tool is already present.

<a name="uv"></a>

**uv — installs the Python package and its dependencies.**

<a name="uv-install"></a>

```sh
mise install uv
mise where uv
```

<a name="uv-result"></a>

You should see the directory of the selected uv version.

<a name="pandoc"></a>

**Pandoc — reads the Markdown source.** GuavaJam uses its pinned parser to validate the manuscript.

<a name="pandoc-install"></a>

```sh
mise install pandoc
mise where pandoc
```

<a name="pandoc-result"></a>

The directory must correspond to the Pandoc version in `mise.toml`.

<a name="package"></a>

**GuavaJam — install the core package.** Stay in the software checkout. Run uv through mise so it uses the selected toolchain.

<a name="install"></a>

```sh
mise exec -- uv sync --locked --package guavajam --no-dev
```

<a name="sync-explain"></a>

- `--locked` uses the reviewed dependency lock and rejects a required lock update.
- `--package guavajam` selects the core workspace package.
- `--no-dev` omits development dependencies.

<a name="sync-result"></a>

The command creates or updates `.venv/` and reports the installed packages. It does not create a work.

<a name="enter-tools"></a>

Make the installed entry point available and enter a shell with the selected tools:

<a name="environment"></a>

```sh
export CODE SOFTWARE
export PATH="$SOFTWARE/.venv/bin:$PATH"
mise exec -- bash --noprofile --norc
```

<a name="env-explain"></a>

The first line passes the software identity and path to the new shell; the second puts the installed package on its command path. The last line starts the tool session. Run the rest of this guide there.

<a name="check-tools"></a>

Check that GuavaJam is on the command path:

<a name="check-guavajam"></a>

```sh
command -v guavajam
guavajam --help
```

<a name="help-result"></a>

The first line should identify `.venv/bin/guavajam` in your software checkout. Help should begin with `usage: guavajam COMMAND [arguments]`. The remaining cells use this entry point.

<a name="scope"></a>

The Bash cells from here onward are the exercised publication fixture. They use the installed software above. Setup and publication observations are described separately in the review evidence; do not interpret them as proof that every machine is configured correctly.

<a name="lab"></a>

## 4. Make a private draft

<a name="lab-intro"></a>

Create an isolated temporary directory. The first command stops the session on an unexpected error or missing variable; the second makes new files private by default.

<a name="variables"></a>

```bash
set -eu
umask 077
LAB=$(mktemp -d)
printf '%s\n' "$LAB"
```

<a name="lab-result"></a>

The printed path is your `LAB`. Both repositories, the temporary key and the reader's retained files will live there. Keep it for inspection; do not reuse it for a real publication.

<a name="identity-intro"></a>

Give Git an example commit identity and ignore your normal global and system Git configuration for this shell:

<a name="identity"></a>

```bash
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
export GIT_AUTHOR_NAME="Example Author" GIT_AUTHOR_EMAIL=author@example.invalid
export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME" GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"
```

<a name="identity-result"></a>

These environment assignments are silent. They do not change your ordinary Git configuration or establish publisher trust.

<a name="new-work"></a>

### Create the work

<a name="initial"></a>

Make the literal settings file outside the new repository. Its title, author, language and rights describe the example; the repository name is local-only, and `GUAVAJAM_TOOL_REF` selects the reviewed software commit.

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

No output is expected. `WORK` is the intended repository path; `$LAB/work.env` now contains its settings.

<a name="init-action"></a>

Initialize with the [native initializer](reference-command-init.md#prerequisites):

<a name="initialize"></a>

```bash
guavajam init work --env "$LAB/work.env" --output "$WORK" --local
```

<a name="init-args"></a>

- `--env` reads the settings file just created.
- `--output` selects the new repository.
- `--local` prevents GitHub creation.

<a name="init-output"></a>

Expect:

<a name="init-result"></a>

```text
Initialized repository: <LAB>/field-notes
Local-only bootstrap: no GitHub repository or secrets were created.
```

<a name="enter-action"></a>

Enter the new repository and check the branch:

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

The administrative commit is on `main`. The current publication branch is unborn: a draft exists, but there is no accepted edition.

<a name="composition"></a>

### Write a field note

<a name="manuscript"></a>

Replace the starter manuscript. The first block describes the work; the heading's explicit anchor makes the observation citable. The quoted heredoc writes the text literally.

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

No output is expected. The manuscript now contains one observation.

<a name="stage-action"></a>

Stage the intended source and list the paths Git tracks under `content/`:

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

Validate those tracked paths with the [native source checker](reference-command-validate-sources.md):

<a name="validate"></a>

```bash
guavajam validate-sources
```

<a name="validation"></a>

```text
Source policy passed: 1 tracked paths checked
```

<a name="commit-action"></a>

Create a separate draft branch, then commit the staged source without a signature. This is not yet a publication.

<a name="draft-commit"></a>

```bash
git switch -c draft
git commit --no-gpg-sign -m "Record the observation"
```

<a name="commit-result"></a>

Expect Git to report a new `draft` branch and a root commit with the message `Record the observation`. The hash varies.

<a name="draft-id-intro"></a>

Record the exact draft commit and display it:

<a name="draft-id"></a>

```bash
DRAFT=$(git rev-parse HEAD)
printf '%s\n' "$DRAFT"
```

<a name="draft-id-output"></a>

The output is a 40-character Git commit SHA, stored as `DRAFT`.

<a name="prepare-action"></a>

Prepare that exact commit with [publication-prepare](reference-command-publication-prepare.md). This validates the committed snapshot and includes private asset qualification; no storage credentials are needed for this text-only work.

<a name="prepare"></a>

```bash
guavajam publication-prepare --revision "$DRAFT"
```

<a name="prepare-result"></a>

The JSON result includes these values (excerpt):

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

The source was prepared, not signed or released. The empty asset list is expected; the command has not checked whether the tide was actually low.

<a name="support"></a>

For more complex source: [Work source](contract-work-source.md), [Supporting documents](contract-supporting.md), [Media and supplements](contract-media.md), [native declarations](reference-source-contract.md#facts) and [resource export](reference-command-resources.md).

<a name="accept"></a>

## 5. Accept the first edition

<a name="key"></a>

Create a temporary SSH signing key outside the work. `-q` suppresses progress, `-t ed25519` chooses the key type, `-N ''` leaves this disposable key without a passphrase, and `-f` selects its path. Never use an unprotected rehearsal key for real publication.

<a name="key-command"></a>

```bash
ssh-keygen -q -t ed25519 -N '' -f "$LAB/publisher"
```

<a name="key-result"></a>

No output is expected. The private key is `$LAB/publisher` and its public key is `$LAB/publisher.pub`. Keep the private key out of the work.

<a name="config-action"></a>

Configure signing for this repository only:

<a name="config"></a>

```bash
git config --local gpg.format ssh
git config --local user.signingkey "$LAB/publisher"
```

<a name="config-meaning"></a>

The first line selects SSH signatures; the second selects the temporary private key. Both are silent.

<a name="sign-intro"></a>

Sign the still-private draft by amending its root commit. `-S` requests a signature; `-m` supplies its message. Never amend a previously accepted edition.

<a name="sign"></a>

```bash
git commit --amend -S -m "Publish the observation"
REV=$(git rev-parse HEAD)
printf '%s\n' "$REV"
```

<a name="sign-result"></a>

Expect Git's amended root-commit summary and a new full SHA on the last line. `REV` identifies the signed commit, not `DRAFT`.

<a name="select-history"></a>

Put the signed commit on the publication branch and switch to it:

<a name="accepted-branch"></a>

```bash
git branch guavajam "$REV"
git switch guavajam
```

<a name="authorization"></a>

Git reports `Switched to branch 'guavajam'`. The signed commit is now on the selected local history. Nothing has been uploaded.

<a name="verify"></a>

## 6. Become a reader

<a name="reader-intro"></a>

Make a separate clone. `--no-local` uses Git transport rather than a shared local object directory; `--single-branch --branch guavajam --no-tags` selects only the publication history.

<a name="reader"></a>

```bash
READER="$LAB/reader"
git clone --no-local --single-branch --branch guavajam --no-tags "$WORK" "$READER"
```

<a name="reader-result"></a>

Git reports the clone destination. The reader is now at `$READER`, separate from the publisher at `$WORK`.

<a name="trust"></a>

In real use, obtain the publisher's public key through a trusted independent channel. Here both roles are yours, so deliberately authorize the example key in an external allowed-signers file.

<a name="policy"></a>

```bash
SIGNERS="$LAB/allowed-signers"
printf 'publisher namespaces="git" %s\n' "$(cat "$LAB/publisher.pub")" > "$SIGNERS"
```

<a name="policy-result"></a>

The command is silent. It writes the public key, a principal and the Git signing namespace to `SIGNERS`, outside both repositories. It does not copy the private key.

<a name="verify-intro"></a>

Ask the [native source verifier](reference-command-publication-check.md) for a citation to the observation:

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

The redirection `>` saves the result as JSON instead of printing it. Read the file:

<a name="citation"></a>

```bash
cat "$LAB/citation.json"
```

<a name="citation-output"></a>

The result includes (excerpt; revision shown as a placeholder):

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

You can now identify the exact source and passage. This check alone does not establish that the commit is on an accepted history.

<a name="catalog-intro"></a>

Discover the reader's accepted history with the [native catalog exporter](reference-command-catalog-export.md). Choose a catalog path outside the repository.

<a name="catalog"></a>

```bash
CATALOG="$LAB/accepted.json"
guavajam catalog-export --repo "$READER" --ref refs/remotes/origin/guavajam \
  --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"
```

<a name="catalog-args"></a>

`--ref` selects the remote-tracking publication branch in the reader's clone; `--output` is the retained catalog. The repository and signer policy are unchanged.

<a name="catalog-output"></a>

```text
Wrote <LAB>/accepted.json for 1 publication(s) at <REV>
```

<a name="catalog-inspect"></a>

Read the catalog:

<a name="first-catalog"></a>

```bash
cat "$CATALOG"
```

<a name="catalog-excerpt"></a>

Look for one item under `editions`, with `revision` equal to `REV`, and `tip` equal to `REV`. Keep the file; it is the reader's continuity baseline. See [catalog format](contract-catalog.md) and [publisher trust and citations](contract-trust.md).

<a name="revise"></a>

## 7. Correct the note

<a name="change"></a>

Return to the publisher's repository and append one sentence. `>>` adds to the file rather than replacing it.

<a name="edit"></a>

```bash
cd "$WORK"
printf '\nThe observation was made from the shore.\n' >> content/manuscript.md
```

<a name="edit-result"></a>

The command is silent. The accepted commit has not yet changed.

<a name="validate-again"></a>

Stage and validate the changed source:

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

Sign a new commit on `guavajam`, leaving the first edition intact. Save its full identity as `NEXT`.

<a name="next"></a>

```bash
git commit -S -m "Clarify the observation"
NEXT=$(git rev-parse HEAD)
printf '%s\n' "$NEXT"
```

<a name="revision-result"></a>

Expect Git's commit summary with `Clarify the observation` and a new SHA. It is a different commit from `REV`.

<a name="fetch-intro"></a>

Ask the reader to fetch the publisher's branch. `git -C` runs Git in the reader's directory. The refspec updates the reader's remote-tracking ref without changing its checked-out source.

<a name="fetch"></a>

```bash
git -C "$READER" fetch origin refs/heads/guavajam:refs/remotes/origin/guavajam
```

<a name="fetch-result"></a>

Git reports an update of `origin/guavajam` from the first commit to the second. This is acquisition, not acceptance.

<a name="update-intro"></a>

Repeat the same catalog export. Because the output file exists, the exporter uses it as the retained baseline.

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

Inspect the updated catalog:

<a name="updated-catalog"></a>

```bash
cat "$CATALOG"
```

<a name="checkpoint"></a>

You should see two ordered editions, first `REV` and then `NEXT`. The tip is `NEXT`. The saved first citation still identifies `REV`.

<a name="continuity"></a>

## 8. Try returning to older history

<a name="challenge"></a>

Make a separate copy of the retained catalog before testing a rollback:

<a name="retain"></a>

```bash
cp "$CATALOG" "$LAB/retained-copy.json"
```

<a name="copy-result"></a>

No output is expected. The copy will let you compare the catalog byte for byte after rejection.

<a name="rollback-intro"></a>

Request the earlier exact commit as the selected history. The `if` wrapper permits the intended failure despite `set -e`; an unexpected success instead stops the rehearsal.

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

The first edition is valid; it is not an acceptable replacement for the newer retained history. Check that the catalog itself is unchanged:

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

`cmp` prints nothing when the two files are identical; the final line is the example's own confirmation. The native test separately checks both exact edition identities, the original citation and the retained bytes. No statement in the note has been proved true.

<a name="end"></a>

Keep `LAB` if you want to inspect the results. To return to your ordinary environment, exit the tool shell and then the separate setup shell. When finished, discard the temporary lab and its example key; do not reuse them.

<a name="continue"></a>

Continue with [Following a publication](guide-publish.md) for real remote repositories, [Publishing with external assets](guide-assets.md) for media and storage, or [Preservation](guide-preserve.md) for recovery. [Publication history](contract-publication.md) describes the underlying acceptance rules. The [software and release guide](guide-software.md) explains reference authority and applicability.
