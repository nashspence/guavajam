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

**Starting point:** Ubuntu 24.04 LTS on an x86-64 computer, with a normal user account permitted to use `sudo`, working Ubuntu package repositories (including Universe), and internet access. No development tools, GitHub account, cloud storage or signing key are assumed. This rehearsal installs some system packages; the work and the separately installed toolchain stay in temporary directories under your home directory.

<a name="observations"></a>

Quoted terminal output comes from the [clean Ubuntu rehearsal](https://github.com/nashspence/guavajam/actions/runs/47020940268). Angle brackets replace varying values; `...` on its own line marks omitted output. These are observations, not a promise of identical results on another machine. Unquoted command blocks are the inputs.

<a name="setup"></a>

## 1. Begin in Ubuntu

<a name="software"></a>

Open your Terminal application. Use Bash so the commands below have the same syntax:

<a name="open-shell"></a>

```sh
bash --noprofile --norc
```

<a name="shell"></a>

Check the operating system and processor before using these installation instructions:

<a name="preflight"></a>

```sh
cat /etc/os-release
uname -m
```

<a name="os-output"></a>

> ```text
> ...
> VERSION_ID="24.04"
> ...
> x86_64
> ```

<a name="os-note"></a>

The first command identifies Ubuntu's release; the second identifies its processor architecture. If either differs, use the installation instructions for your platform rather than these Ubuntu x86-64 downloads.

<a name="stop-rule"></a>

Keep this shell open. Stop on any unexpected error; the following command also stops the dedicated shell on a failed operation or pipeline.

<a name="failure-mode"></a>

```sh
set -e -o pipefail
```

<a name="apt-intro"></a>

**APT** installs software from Ubuntu's package repositories. Refresh its package list; `sudo` requests administrator permission. If prompted, enter your own password (it may not appear as you type).

<a name="apt-update"></a>

```sh
sudo apt-get update
```

<a name="apt-result"></a>

Expect package-index download messages and a successful return to the prompt. Stop if the update fails. In the install commands below, `--yes` confirms installation of the named package and its dependencies; omit it to review the transaction before agreeing. Already installed packages need not be installed again.

<a name="certificates"></a>

### Prepare HTTPS access

<a name="ca-explanation"></a>

Git and our later downloads use HTTPS. Ubuntu's certificate bundle lets them verify servers' TLS certificates.

<a name="ca-install"></a>

```sh
sudo apt-get install --yes --no-install-recommends ca-certificates
```

<a name="ca-result"></a>

APT reports the certificate bundle installed or already at its selected version. `--no-install-recommends` installs required dependencies without unrelated recommended packages.

<a name="git-tool"></a>

### Obtain Git

<a name="git-purpose"></a>

Git retrieves the source and later records its editions.

<a name="git-install"></a>

```sh
sudo apt-get install --yes --no-install-recommends git
```

<a name="git-check"></a>

```sh
git --version
```

<a name="git-output"></a>

> ```text
> git version 2.43.0
> ```

<a name="git-note"></a>

Ubuntu may supply a patched or newer version. Git 2.34 or newer is needed for SSH signing.

<a name="selected"></a>

## 2. Obtain the reviewed software

<a name="selection"></a>

Open the [reference manifest](../manuscript.md#software) linked under *About this work*. Find `origin.revision` and copy its full 40-character software commit (not `tree` or the documentation edition). For released software use its retained release evidence instead.

<a name="choose-code"></a>

```sh
read -r -p 'Exact reviewed software commit SHA: ' CODE
[[ "$CODE" =~ ^[0-9a-f]{40}$ ]]
```

<a name="selection-result"></a>

The prompt reads your selection into `CODE`. The second line accepts only a full lowercase Git SHA-1; it is silent on success. If it fails, restart this setup with the correct identity.

<a name="clone-context"></a>

Create a private setup directory. Keep its printed path if you want to return later.

<a name="setup-directory"></a>

```sh
umask 077
SETUP=$(mktemp -d "$HOME/guavajam-setup.XXXXXX")
printf '%s\n' "$SETUP"
```

<a name="setup-path"></a>

> ```text
> /home/<user>/guavajam-setup.<random>
> ```

<a name="clone-intro"></a>

Give the software checkout a path inside `SETUP`; clone the public repository there.

<a name="clone-code"></a>

```sh
SOFTWARE="$SETUP/guavajam"
git clone https://github.com/nashspence/guavajam.git "$SOFTWARE"
```

<a name="clone-result"></a>

> ```text
> Cloning into '<SETUP>/guavajam'...
> ```

<a name="checkout-intro"></a>

Enter the new checkout and select the reviewed commit. `--detach` selects a commit rather than a moving branch.

<a name="checkout-code"></a>

```sh
cd "$SOFTWARE"
git checkout --detach "$CODE"
```

<a name="checkout-result"></a>

> ```text
> HEAD is now at <short SHA> <commit message>
> ```

<a name="check-intro"></a>

Confirm the full selected identity:

<a name="check-code"></a>

```sh
git rev-parse HEAD
[[ "$(git rev-parse HEAD)" == "$CODE" ]]
```

<a name="commit-match"></a>

The first line prints the commit. The second stops if it differs from `CODE`. Review the chosen source and its configuration before running any of its code.

<a name="toolchain"></a>

## 3. Assemble the toolchain

<a name="pins"></a>

GuavaJam records the tool versions it expects. Inspect that configuration:

<a name="read-pins"></a>

```sh
cat mise.toml
```

<a name="pins-output"></a>

> ```text
> [tools]
> python = "3.12.12"
> uv = "0.11.24"
> node = "24.10.0"
> pandoc = "3.12.1"
> ```

<a name="pin-context"></a>

We need Python, uv and Pandoc for the core. Node is used by other workspace tooling; this rehearsal leaves it out.

<a name="mise-tool"></a>

### Obtain mise

<a name="mise-purpose"></a>

[mise](https://mise.jdx.dev/installing-mise.html) selects the recorded versions. We will install a specific upstream release, verify it before execution, and keep it in `SETUP` instead of replacing any existing installation.

<a name="curl-intro"></a>

**curl** retrieves the release files over HTTPS.

<a name="curl-install"></a>

```sh
sudo apt-get install --yes --no-install-recommends curl
```

<a name="curl-check"></a>

```sh
curl --version
```

<a name="curl-output"></a>

Expect a version line starting with `curl`. Do not continue on a missing-command error.

<a name="minisign-intro"></a>

**minisign** verifies the publisher's signature on the release's checksum list.

<a name="minisign-install"></a>

```sh
sudo apt-get install --yes --no-install-recommends minisign
```

<a name="minisign-check"></a>

```sh
minisign -v
```

<a name="minisign-output"></a>

Expect a version report from minisign (Ubuntu 24.04 supplies the 0.11 series).

<a name="mise-files"></a>

Choose the [mise 2026.11.0 release](https://github.com/jdx/mise/releases/tag/v2026.11.0) used for this rehearsal. Make separate directories for downloaded files and the executable, then enter the download directory.

<a name="mise-location"></a>

```sh
mkdir "$SETUP/download" "$SETUP/bin"
cd "$SETUP/download"
MISE_RELEASE=https://github.com/jdx/mise/releases/download/v2026.11.0
MISE_ASSET=mise-v2026.11.0-linux-x64
```

<a name="mise-location-result"></a>

Silent. The two variables identify the release URL and the Linux x86-64 binary.

<a name="mise-download-intro"></a>

Download the executable, checksum list and its detached signature. The flags reject HTTP errors (`--fail`), follow redirects (`--location`), and save each original filename (`--remote-name`).

<a name="mise-download"></a>

```sh
curl --fail --location --remote-name "$MISE_RELEASE/$MISE_ASSET"
curl --fail --location --remote-name "$MISE_RELEASE/SHASUMS256.txt"
curl --fail --location --remote-name "$MISE_RELEASE/SHASUMS256.txt.minisig"
```

<a name="mise-download-output"></a>

Expect three transfer-progress reports and three files in the current directory. A download is not yet a verified installation.

<a name="mise-verify-intro"></a>

Verify the checksum list against mise's expected public signing key. This key is published in the [upstream manual installation instructions](https://mise.jdx.dev/installing-mise.html#manual-download); your trust decision should come from that source, not from the downloaded signature.

<a name="mise-signature"></a>

```sh
minisign -Vm SHASUMS256.txt \
  -P RWTC3g8W3z4RZK3V3qv7fa1QY4JEWyBtqIHW+85QlJpZc5yG+uNYNBSZ
```

<a name="mise-signature-output"></a>

> ```text
> Signature and comment signature verified
> ```

<a name="mise-checksum-intro"></a>

Check the downloaded binary against that verified list. `--ignore-missing` skips other platform files that we did not download. Only the selected binary should be present among the release payloads.

<a name="mise-checksum"></a>

```sh
sha256sum --check --ignore-missing SHASUMS256.txt
```

<a name="mise-checksum-output"></a>

> ```text
> ./mise-v2026.11.0-linux-x64: OK
> ```

<a name="mise-install-intro"></a>

Only after both checks succeed, copy the binary to `SETUP/bin/mise` with executable permissions. Put that directory first on this shell's command search path (`PATH`).

<a name="mise-install"></a>

```sh
install -m 0755 "$MISE_ASSET" "$SETUP/bin/mise"
export PATH="$SETUP/bin:$PATH"
```

<a name="mise-version"></a>

```sh
command -v mise
mise --version
```

<a name="mise-version-output"></a>

> ```text
> <SETUP>/bin/mise
> 2026.11.0 linux-x64 (2026-11-03)
> ```

<a name="mise-state-intro"></a>

Keep mise's installed tools, configuration, cache and trust state inside the setup directory. These [directory variables](https://mise.jdx.dev/directories.html) affect this shell and its children, not your shell startup files.

<a name="mise-state"></a>

```sh
export MISE_DATA_DIR="$SETUP/mise/data"
export MISE_CONFIG_DIR="$SETUP/mise/config"
export MISE_CACHE_DIR="$SETUP/mise/cache"
export MISE_STATE_DIR="$SETUP/mise/state"
```

<a name="mise-state-result"></a>

Silent. Each directory has a separate purpose; the tools will live under `MISE_DATA_DIR`.

<a name="trust-config-intro"></a>

Return to the software checkout. Approve the reviewed tool configuration explicitly, then exclude Node for this exercise.

<a name="trust-config"></a>

```sh
cd "$SOFTWARE"
mise trust
export MISE_DISABLE_TOOLS=node
```

<a name="trust-context"></a>

mise records configuration trust locally. Neither command changes the committed `mise.toml`.

<a name="python"></a>

### Install Python

<a name="python-purpose"></a>

Python runs GuavaJam. Ask mise to install the version selected by `mise.toml`:

<a name="python-install"></a>

```sh
mise install python
```

<a name="python-locate"></a>

Check where mise installed it:

<a name="python-where"></a>

```sh
mise where python
```

<a name="python-path"></a>

> ```text
> <SETUP>/mise/data/installs/python/3.12.12
> ```

<a name="uv"></a>

### Install uv

<a name="uv-purpose"></a>

uv installs the Python package and its locked dependencies.

<a name="uv-install"></a>

```sh
mise install uv
```

<a name="uv-where"></a>

```sh
mise where uv
```

<a name="uv-path"></a>

> ```text
> <SETUP>/mise/data/installs/uv/0.11.24
> ```

<a name="pandoc"></a>

### Install Pandoc

<a name="pandoc-purpose"></a>

Pandoc parses the Markdown source so GuavaJam can validate its structure.

<a name="pandoc-install"></a>

```sh
mise install pandoc
```

<a name="pandoc-where"></a>

```sh
mise where pandoc
```

<a name="pandoc-path"></a>

> ```text
> <SETUP>/mise/data/installs/pandoc/3.12.1
> ```

<a name="package"></a>

### Install GuavaJam

<a name="package-purpose"></a>

Stay in `SOFTWARE`. Run uv using mise's tools to install the core package from the reviewed checkout.

<a name="install"></a>

```sh
mise exec -- uv sync --locked --package guavajam --no-dev
```

<a name="sync-explain"></a>

- `--locked`: reject a required change to the dependency lock.
- `--package guavajam`: select the core package.
- `--no-dev`: omit development dependencies.

<a name="sync-result"></a>

Recorded installation output (excerpt):

<a name="sync-output"></a>

> ```text
> Using CPython 3.12.12 interpreter at: <SETUP>/mise/data/installs/python/3.12.12/bin/python3
> Creating virtual environment at: .venv
> ...
>  + guavajam==0.1.0 (from file://<SOFTWARE>)
> ```

<a name="ssh-tool"></a>

### OpenSSH

<a name="ssh-purpose"></a>

We will sign an edition and verify its signature. OpenSSH supplies `ssh-keygen`, which Git uses for both.

<a name="ssh-install"></a>

```sh
sudo apt-get install --yes --no-install-recommends openssh-client
```

<a name="ssh-check"></a>

```sh
command -v ssh-keygen
```

<a name="ssh-output"></a>

> ```text
> /usr/bin/ssh-keygen
> ```

<a name="ssh-note"></a>

System installation ends here. The remaining operations run as your regular user.

<a name="enter-tools"></a>

### Enter the tool environment

<a name="environment-intro"></a>

The installed Python entry point lives in the checkout's `.venv/bin` directory. Export the paths needed later, add the entry point to `PATH`, then start Bash with mise's selected tools.

<a name="environment"></a>

```sh
export CODE SOFTWARE SETUP
export PATH="$SOFTWARE/.venv/bin:$PATH"
mise exec -- bash --noprofile --norc
```

<a name="env-explain"></a>

You are now in a second shell. Keep it open as you move between the software checkout and the work. These paths remain available even outside the software repository.

<a name="check-tools"></a>

Confirm the tools that this shell will actually use:

<a name="check-guavajam"></a>

```sh
python --version
uv --version
pandoc --version
command -v guavajam
guavajam --help
```

<a name="help-output"></a>

> ```text
> Python 3.12.12
> uv 0.11.24 (x86_64-unknown-linux-gnu)
> pandoc 3.12.1
> <SOFTWARE>/.venv/bin/guavajam
> usage: guavajam COMMAND [arguments]
> ...
> ```

<a name="help-result"></a>

The versions must match the selected configuration, and the GuavaJam path must be inside the reviewed checkout. The help lists commands. If any check differs, stop and resolve the tool selection before creating source.

<a name="scope"></a>

This is an authored rehearsal; [native-generated reference](guide-software.md#basis) takes precedence for the declarations it covers. Silent commands return to the prompt. The following Bash cells match the trusted exercised fixture.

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

The printed path is `LAB`. It holds both repositories, the example key and the reader's files, separately from `SETUP`.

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

Recorded output:

<a name="init-result"></a>

> ```text
> Initialized repository: <LAB>/field-notes
> Local-only bootstrap: no GitHub repository or secrets were created.
> ```

<a name="enter-action"></a>

Enter the repository; show its current branch:

<a name="enter"></a>

```bash
cd "$WORK"
git branch --show-current
```

<a name="branch-output"></a>

> ```text
> guavajam
> ```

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

> ```text
> content/manuscript.md
> ```

<a name="validate-action"></a>

Check it with the [native source validator](reference-command-validate-sources.md):

<a name="validate"></a>

```bash
guavajam validate-sources
```

<a name="validation"></a>

> ```text
> Source policy passed: 1 tracked paths checked
> ```

<a name="commit-action"></a>

Create a draft branch, then make an unsigned commit:

<a name="draft-commit"></a>

```bash
git switch -c draft
git commit --no-gpg-sign -m "Record the observation"
```

<a name="commit-result"></a>

Git creates the draft branch and reports its root commit:

<a name="draft-commit-output"></a>

> ```text
> Switched to a new branch 'draft'
> [draft (root-commit) <short SHA>] Record the observation
>  1 file changed, 12 insertions(+)
>  create mode 100644 content/manuscript.md
> ```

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

Recorded JSON output (excerpt):

<a name="prepare-output"></a>

> ```text
> {
>   "asset_origin": null,
>   "assets": [],
>   "assets_verified": true,
>   ...
>   "public_delivery_verified": false,
>   ...
>   "revision": "<DRAFT>",
>   ...
> }
> ```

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

Recorded JSON output (excerpt):

<a name="citation-excerpt"></a>

> ```text
> {
>   ...
>   "assets_verified": false,
>   "citation": {
>     "anchor": "observation",
>     ...
>     "revision": "<REV>",
>     ...
>   },
>   ...
> }
> ```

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

> ```text
> Wrote <LAB>/accepted.json for 1 publication(s) at <REV>
> ```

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

> ```text
> Source policy passed: 1 tracked paths checked
> ```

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

Recorded update:

<a name="fetch-output"></a>

> ```text
> From <LAB>/field-notes
>    <old short SHA>..<new short SHA>  guavajam   -> origin/guavajam
> ```

<a name="update-intro"></a>

Repeat catalog export. The existing file is the continuity baseline:

<a name="update-catalog"></a>

```bash
guavajam catalog-export --repo "$READER" --ref refs/remotes/origin/guavajam \
  --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"
```

<a name="update-output"></a>

> ```text
> Wrote <LAB>/accepted.json for 2 publication(s) at <NEXT>
> ```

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

> ```text
> Catalog export failed: discovery: accepted revision must remain on the first-parent history
> ```

<a name="rollback-meaning"></a>

A valid old edition cannot replace the retained history. Compare the two files:

<a name="unchanged"></a>

```bash
cmp "$CATALOG" "$LAB/retained-copy.json"
printf '%s\n' 'Rollback refused; checkpoint unchanged.'
```

<a name="final-output"></a>

> ```text
> Rollback refused; checkpoint unchanged.
> ```

<a name="interpretation"></a>

`cmp` is silent on equality. The final line is the fixture's confirmation. Native tests also assert both edition identities and the first citation.

<a name="end"></a>

Record the absolute paths of `SETUP` and `LAB` if you want to continue. To leave, type `exit` in the tool shell, then again in the setup shell. Keep both directories to inspect or resume; remove the rehearsal directories and example key when no longer needed. Ubuntu packages installed with APT remain installed.

<a name="continue"></a>

Next: [follow a real publication](guide-publish.md), [add external assets](guide-assets.md), or [preserve an edition](guide-preserve.md). See [publication history](contract-publication.md) and [software and releases](guide-software.md) for the exact model and applicability.
