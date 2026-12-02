---
title: "Your first work"
abstract: "Write a small work, accept a signed edition, give a reader an independent copy, and check that a later edition preserves the first."
metadata:
  Component: "guavajam"
  Basis: Authored
---

<a name="metadata"></a>

<a name="start"></a>

Let us write a field note and return to it after a correction. We will use a local publisher and a separate reader on the same computer. Nothing will be uploaded. There is no hosting account, S3 bucket, remote signer, or production key to configure. By the end we will have two accepted editions, a citation to the first, and a reader's retained catalog.

<a name="setup"></a>

## Prepare a place to work

<a name="software"></a>

You need Git with SSH signing support, OpenSSH's ssh-keygen, Bash, standard shell utilities, and [mise](https://mise.jdx.dev/getting-started.html). Select the exact reviewed software SHA from your release evidence or the origin recorded in this edition's [reference manifest](../manuscript.md#software); a version number alone is insufficient. The [native distribution reference](reference-distributions.md#versions) identifies the package. In a fresh Bash shell, acquire that exact software, review its configuration, install the pinned tools and core package, and enter a dedicated shell. Do not run software you have not chosen to trust.

<a name="install"></a>

```sh
set -e
read -r -p 'Exact reviewed software commit SHA: ' CODE
SOFTWARE=$(mktemp -d)/guavajam
git clone https://github.com/nashspence/guavajam.git "$SOFTWARE"
cd "$SOFTWARE"
git checkout --detach "$CODE"
mise trust
mise install
mise exec -- uv sync --locked --package guavajam --no-dev
export CODE="$(git rev-parse HEAD)"
export PATH="$PWD/.venv/bin:$PATH"
mise exec -- bash
```

<a name="scope"></a>

This setup may download pinned dependencies. If you already have the same reviewed checkout and pinned core environment, start in its dedicated shell with CODE set to that full software commit instead. The journey below assumes the tools are now available in this shell. Run the Bash cells in order in that same shell. The software-side fixture exercises precisely these cells; the installation step and real remote hosting are outside that fixture. We use temporary example identities and a new SSH key, not your real publication credentials. If a command fails, stop and investigate before continuing.

<a name="variables"></a>

```bash
set -eu
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
LAB=$(mktemp -d)
WORK="$LAB/field-notes"
READER="$LAB/reader"
SIGNERS="$LAB/allowed-signers"
CATALOG="$LAB/accepted.json"
export GIT_AUTHOR_NAME="Example Author" GIT_AUTHOR_EMAIL=author@example.invalid
export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME" GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"
```

<a name="context"></a>

LAB is an external temporary directory. WORK will be the publisher's repository; READER will be a separate clone. SIGNERS and CATALOG will remain outside both. CODE is the exact reviewed software commit captured above, not a commit in the work. Git configuration and commit identity for this shell are isolated from your ordinary configuration.

<a name="new-work"></a>

## Start with an unpublished work

<a name="initial"></a>

The initializer needs a literal settings file even in local mode. The example repository name is only a name here, not a request to create a GitHub repository. Create the file outside the new work and then enter the directory the initializer creates. See the [native initializer declaration](reference-command-init.md#prerequisites).

<a name="initialize"></a>

```bash
umask 077
cat > "$LAB/work.env" <<EOF
GUAVAJAM_REPO=example/field-notes
GUAVAJAM_TITLE=Field Notes
GUAVAJAM_AUTHOR=Example Author
GUAVAJAM_LANGUAGE=en
GUAVAJAM_RIGHTS=all-rights-reserved
GUAVAJAM_TOOL_REF=$CODE
EOF
guavajam init work --env "$LAB/work.env" --output "$WORK" --local
cd "$WORK"
```

<a name="draft"></a>

The initializer writes an administrative commit on main and leaves an unborn publication branch with a manuscript draft. No content has been accepted yet. You can inspect the two histories independently. If you already have a software repository and want to attach a work without altering that checkout, the initializer's --attach path requires its own new external worktree; that is a different starting point, not another step in this example.

<a name="composition"></a>

## Write and qualify the observation

<a name="manuscript"></a>

A manuscript declares its title and authorship in front matter. The body can remain very small. Replace the starter text, stage the intended source, validate the working copy, and make an unsigned private draft on a separate branch. The commit gives the exact source that preparation will inspect.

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
git add content
guavajam validate-sources
git switch -c draft
git commit --no-gpg-sign -m "Record the observation"
DRAFT=$(git rev-parse HEAD)
guavajam publication-prepare --revision "$DRAFT"
```

<a name="validation"></a>

The source check reports one tracked path checked. Preparation returns a record for DRAFT with no external assets and public_delivery_verified false. This checks the committed source, not whether the observation is true. No storage credentials are needed, and there is no reason to run a second asset qualification command: preparation already includes it. The [native source and preparation references](reference-command-publication-prepare.md) describe the actual declarations; [source validation](reference-command-validate-sources.md) explains its inputs.

<a name="support"></a>

As a work grows, put material a reader may want to explore separately in supporting documents; use a specific title, abstract, stable anchors and ordinary same-edition links. [Work source](contract-work-source.md), [Supporting documents](contract-supporting.md), [Media and passive supplements](contract-media.md), and [native source declarations](reference-source-contract.md#facts) describe the format. The [resource exporter](reference-command-resources.md) can supply installed examples and templates.

<a name="accept"></a>

## Accept one edition

<a name="key"></a>

We will approve the exact draft by signing its amended root commit, then select that signed commit as the first publication. The temporary SSH key is created outside both repositories. The new signed commit has a different identity from DRAFT; it is the commit on guavajam that the reader will verify. This is a local rehearsal, not a remotely published edition.

<a name="sign"></a>

```bash
ssh-keygen -q -t ed25519 -N '' -f "$LAB/publisher"
git config --local gpg.format ssh
git config --local user.signingkey "$LAB/publisher"
git commit --amend -S -m "Publish the observation"
REV=$(git rev-parse HEAD)
git branch guavajam "$REV"
git switch guavajam
```

<a name="authorization"></a>

A signature alone would not select the edition: putting REV on the publication branch establishes the publisher's selected history. For an existing remote work, use its reviewed signed integration procedure instead; never rewrite accepted history with an amend. The private key remains outside the work.

<a name="verify"></a>

## Let a reader check the work

<a name="trust"></a>

In a real relationship, a reader obtains the public signing key from an independently trusted channel. In this controlled rehearsal we deliberately trust the example key we just created, which lets us construct the reader's policy outside either repository. Clone only the publication branch using Git transport, not a shared object directory. Check the exact signed revision and its observation anchor, then discover accepted history from the explicit remote-tracking ref.

<a name="reader"></a>

```bash
printf 'publisher namespaces="git" %s\n' "$(cat "$LAB/publisher.pub")" > "$SIGNERS"
git clone --no-local --single-branch --branch guavajam --no-tags "$WORK" "$READER"
guavajam publication-check --repo "$READER" --revision "$REV" \
  --ssh-allowed-signers "$SIGNERS" --anchor observation --offline > "$LAB/citation.json"
guavajam catalog-export --repo "$READER" --ref refs/remotes/origin/guavajam \
  --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"
```

<a name="first-observation"></a>

The exact-revision check writes a JSON verification and citation record to LAB/citation.json. The catalog command establishes the reader's first checkpoint and reports one publication. The source check and the history check answer different questions. [Native verification](reference-command-publication-check.md), [Native catalog export](reference-command-catalog-export.md), [Publisher trust and citations](contract-trust.md), and [Catalog format](contract-catalog.md) provide the precise reference.

<a name="revise"></a>

## Return after a clarification

<a name="change"></a>

The first note now needs context. Add a sentence to the publisher's manuscript, validate it, and sign a new commit on the publication branch. The reader fetches that branch to the same remote-tracking ref and reruns the same export, keeping the previous output file.

<a name="next"></a>

```bash
cd "$WORK"
printf '\nThe observation was made from the shore.\n' >> content/manuscript.md
git add content
guavajam validate-sources
git commit -S -m "Clarify the observation"
NEXT=$(git rev-parse HEAD)
git -C "$READER" fetch origin refs/heads/guavajam:refs/remotes/origin/guavajam
guavajam catalog-export --repo "$READER" --ref refs/remotes/origin/guavajam \
  --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"
```

<a name="checkpoint"></a>

The export should report two publications. It uses the existing output as the baseline, checking the exact accepted prefix and first-parent tip. The earlier citation still identifies the first edition; it is not silently retargeted to the clarification.

<a name="continuity"></a>

## Try an inconsistent history

<a name="challenge"></a>

A valid signed earlier edition is not a sufficient replacement for the accepted history. Ask the reader to select the first revision again without touching either repository's refs. The command must fail; keep and compare a copy of the retained catalog, then check both accepted identities and the earlier citation.

<a name="reject"></a>

```bash
cp "$CATALOG" "$LAB/retained-copy.json"
if guavajam catalog-export --repo "$READER" --ref "$REV" \
    --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"; then
  echo "Unexpected acceptance of an earlier history" >&2
  exit 1
fi
cmp "$CATALOG" "$LAB/retained-copy.json"
python - "$CATALOG" "$REV" "$NEXT" "$LAB/citation.json" <<'PY'
import json, sys
from pathlib import Path
catalog = json.loads(Path(sys.argv[1]).read_text())
assert [e["revision"] for e in catalog["editions"]] == sys.argv[2:4]
assert catalog["tip"] == sys.argv[3]
citation = json.loads(Path(sys.argv[4]).read_text())
assert citation["citation"]["revision"] == sys.argv[2]
assert citation["citation"]["anchor"] == "observation"
assert citation["assets_verified"] is False
print("Two editions retained; rollback refused; checkpoint unchanged.")
PY
```

<a name="interpretation"></a>

The concluding assertion reports two retained editions, a refused rollback and an unchanged checkpoint. The actual identities and signed dates vary per execution. This rehearsal establishes that the tested journey preserves the first edition and rejects that particular rollback, not that all future source or signing decisions will be trustworthy. Keep LAB for inspection or discard the entire temporary directory and key when finished. Exit the dedicated shell to return to your normal environment.

<a name="continue"></a>

For a real publisher or a reader following somebody else's work, continue with [Following a publication](guide-publish.md). If the note needs a figure or recording, [Publishing with external assets](guide-assets.md) extends the same workflow across a separate storage boundary. The [preservation guide](guide-preserve.md) explains what to retain. The [native publication history contract owners](contract-publication.md) describe the acceptance rules.
