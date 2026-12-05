---
title: Example publication
abstract: "A local field note, two signed editions, a citation and a retained catalog."
metadata:
  type: workflow
  component: guavajam
  basis: authored
  architecture: "x86-64"
  os: "ubuntu 24.04"
  shell: "dash"
---

<a name="metadata"></a>

<a name="start"></a>

I used a coding agent to publish a field note locally, make a separate reader copy and publish a correction.

<a name="goal"></a>

The exercise produced two signed editions, a citation to the first observation and a retained *catalog*, a record of the accepted editions. The catalog rejected a return to older history.

<a name="limits"></a>

I recorded this exercise separately on Ubuntu 24.04 with the pinned tools installed and `/bin/sh` resolved to dash. It did not continue the minimal installation container. The fixture supplied `SETUP`, `SOFTWARE` and the exact `CODE`; the work and publisher key were disposable and local. No hosting account, cloud store or existing signing key was used. [Installation](guide-install.md#scope) describes the separately recorded setup exercise.

<a name="reading-turns"></a>

The numbered invocations and responses are from the linked recording. *stdout* is normal command output; *stderr* carries diagnostics and progress. An *exit code* reports the outcome of a completed command; `0` normally means success. Angle brackets replace varying values, `...` marks omissions, and bracketed prose describes effects rather than terminal text. The retained record normalizes paths, commit IDs and terminal formatting. The [generated specs](guide-software.md#basis) state the command declarations.

<a name="lab"></a>

## 1. Private draft

<a name="isolated-work"></a>

The agent kept the author and reader copies in separate directories. A *draft* is work still being reviewed; an *edition* is a version accepted into publication history.

<a name="workspace-1"></a>

1. I kept the example work and key private.

   ```sh
   umask 077
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   > *[No stdout or stderr.]*

<a name="workspace-2"></a>

2. I created a workspace separate from the setup directory.

   ```sh
   LAB=$(mktemp -d)
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `LAB` stores its absolute path.

<a name="workspace-3"></a>

3. I displayed the workspace path.

   ```sh
   printf '%s\n' "$LAB"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   Standard output excerpt:

   > ```text
   > /tmp/tmp.XR0jxCFsC9
   > ```

<a name="identity-1"></a>

4. I ignored regular Git configuration within this disposable shell.

   ```sh
   export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `GIT_CONFIG_GLOBAL` and `GIT_CONFIG_SYSTEM` point to the empty device; ordinary config files are not modified.

<a name="identity-2"></a>

5. I gave example commits an author identity.

   ```sh
   export GIT_AUTHOR_NAME="Example Author" GIT_AUTHOR_EMAIL=author@example.invalid
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `GIT_AUTHOR_NAME` and `GIT_AUTHOR_EMAIL` identify the author, not a trusted signer.

<a name="identity-3"></a>

6. I gave example commits a committer identity.

   ```sh
   export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME" GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `GIT_COMMITTER_NAME` and `GIT_COMMITTER_EMAIL` reuse the example identity.

<a name="new-work"></a>

### Work initialization

<a name="settings-1"></a>

1. I chose the destination for the publisher's new repository.

   ```sh
   WORK="$LAB/field-notes"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `WORK` did not already exist.

<a name="settings-2"></a>

2. I wrote the initializer's settings outside the new work. A literal external settings file is required even in local mode.

   ```sh
   cat > "$LAB/work.env" <<EOF
   GUAVAJAM_REPO=example/field-notes
   GUAVAJAM_TITLE=Field Notes
   GUAVAJAM_AUTHOR=Example Author
   GUAVAJAM_LANGUAGE=en
   GUAVAJAM_RIGHTS=all-rights-reserved
   GUAVAJAM_TOOL_REF=$CODE
   EOF
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `>` writes the file; the [heredoc](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html) ends at EOF and expands `$CODE`.
   - Repository, title, author, language and rights describe the example; `GUAVAJAM_TOOL_REF` names the selected software commit.

<a name="initialize"></a>

3. I used [guavajam init](reference-command-init.md#usage) to create the work. A *repository* holds the source files and their saved Git history. The example already has an author identity and a new destination.

   ```sh
   guavajam init work --env "$LAB/work.env" --output "$WORK" --local
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   Standard output excerpt:

   > ```text
   > Initialized repository: /tmp/tmp.XR0jxCFsC9/field-notes
   > Local-only bootstrap: no GitHub repository or secrets were created.
   > ```

   Notes:

   - `work` selects the initializer.
   - `--env` selects the settings file; `--output` selects the new repository.
   - `--local` prevents GitHub operations. Signing and acceptance remain separate.

<a name="enter-1"></a>

4. I entered the new publisher repository.

   ```sh
   cd "$WORK"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   > *[No stdout or stderr.]*

<a name="enter-2"></a>

5. I used [git branch](https://git-scm.com/docs/git-branch) to inspect the current *branch*, a named line of Git history.

   ```sh
   git branch --show-current
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   Standard output excerpt:

   > ```text
   > guavajam
   > ```

   Notes:

   - `--show-current` prints the branch name. The setup files have a saved commit on `main`; the publication branch does not yet have a commit of its own.

<a name="composition"></a>

### Field note

<a name="manuscript"></a>

1. I wrote the field note. The *front matter*, the settings block at the beginning, describes the work. The explicit *anchor*, a named place in the text, identifies the observation. See [source declarations](reference-source-contract.md#facts) and [work source](contract-work-source.md).

   ```sh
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

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - The quoted heredoc delimiter writes the text literally; `>` replaces the starter manuscript.

<a name="stage-1"></a>

2. I used [git add](https://git-scm.com/docs/git-add) to *stage* the source, selecting the changes for the next saved revision.

   ```sh
   git add content
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `content` selects the work's source tree rather than the whole checkout.

<a name="stage-2"></a>

3. I used [git ls-files](https://git-scm.com/docs/git-ls-files) to see tracked paths.

   ```sh
   git ls-files content
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   Standard output excerpt:

   > ```text
   > content/manuscript.md
   > ```

   Notes:

   - `content` restricts the listing to source.

<a name="validate"></a>

4. I used [guavajam validate-sources](reference-command-validate-sources.md#usage) to check the tracked source's working-tree files.

   ```sh
   guavajam validate-sources
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   Standard output excerpt:

   > ```text
   > Source policy passed: 1 tracked paths checked
   > ```

<a name="draft-1"></a>

5. I used [git switch](https://git-scm.com/docs/git-switch) to create a draft branch before accepting any edition.

   ```sh
   git switch -c draft
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   Standard error excerpt:

   > ```text
   > Switched to a new branch 'draft'
   > ```

   Notes:

   - `-c draft` creates and selects the new branch.

<a name="draft-2"></a>

6. I used [git commit](https://git-scm.com/docs/git-commit) to save an unsigned draft. A *commit* records the selected files and their place in Git history.

   ```sh
   git commit --no-gpg-sign -m "Record the observation"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   Standard output excerpt:

   > ```text
   > [draft (root-commit) e91468f] Record the observation
   >  1 file changed, 12 insertions(+)
   >  create mode 100644 content/manuscript.md
   > ```

   Notes:

   - `--no-gpg-sign` makes the commit unsigned; `-m` supplies its message.

<a name="draft-id-1"></a>

7. I saved the exact identity of the draft commit.

   ```sh
   DRAFT=$(git rev-parse HEAD)
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `DRAFT` receives the full SHA.

<a name="draft-id-2"></a>

8. I displayed the draft identity.

   ```sh
   printf '%s\n' "$DRAFT"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   Standard output excerpt:

   > ```text
   > e91468f115919510ecef1df45cdea155c45c3189
   > ```

<a name="prepare"></a>

9. I used [guavajam publication-prepare](reference-command-publication-prepare.md#usage) to qualify the committed draft. Preparation includes private asset qualification; a text-only work needs no storage credentials.

   ```sh
   guavajam publication-prepare --revision "$DRAFT"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   Standard output excerpt:

   > ```text
   > {
   >   "asset_origin": null,
   >   "assets": [],
   >   "assets_verified": true,
   >   "content_tree": "79fa67dc88433cb111bd533b51e69dfda56a08c6",
   >   "manuscript": "content/manuscript.md",
   >   "public_delivery_verified": false,
   >   "retention_verified": false,
   >   "revision": "e91468f115919510ecef1df45cdea155c45c3189",
   >   "schema": "guavajam.publication-preparation.v1",
   >   "source_tree": "ab1483a0f7e9c61e0746a2d8fa5c7daf1c2414eb"
   > }
   > ```

   Notes:

   - `--revision "$DRAFT"` selects that exact commit rather than moving working-tree bytes.
   - Empty assets and false public-delivery verification are expected. Preparation is not signing or acceptance.

<a name="accept"></a>

## 2. First edition

<a name="support"></a>

Related specs: [supporting documents](contract-supporting.md), [media](contract-media.md), [resource export](reference-command-resources.md) and [source declarations](reference-source-contract.md#facts).

<a name="key"></a>

1. I created a disposable publisher key outside the work with [ssh-keygen](https://man.openbsd.org/ssh-keygen). Its private part makes a *digital signature*, a mark verifiable with the public part. This key had no passphrase.

   ```sh
   ssh-keygen -q -t ed25519 -N '' -f "$LAB/publisher"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `-q` suppresses progress; `-t ed25519` selects the key type.
   - `-N ''` sets an empty passphrase for the rehearsal; `-f` selects the private key path. The public key ends in .pub.

<a name="signing-config-1"></a>

2. I used [git config](https://git-scm.com/docs/git-config) to select SSH signatures for this repository.

   ```sh
   git config --local gpg.format ssh
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `--local` limits the change to this repository; `gpg.format ssh` selects the signature format.

<a name="signing-config-2"></a>

3. I selected the disposable signing key.

   ```sh
   git config --local user.signingkey "$LAB/publisher"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `user.signingkey` points to the private key outside the work.

<a name="sign-1"></a>

4. I signed the unpublished draft.

   ```sh
   git commit --amend -S -m "Publish the observation"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   Standard output excerpt:

   > ```text
   > [draft 86c076a] Publish the observation
   >  Date: Sat Dec 5 02:01:17 2026 +0000
   >  1 file changed, 12 insertions(+)
   >  create mode 100644 content/manuscript.md
   > ```

   Notes:

   - `--amend` replaces only the unpublished commit; `-S` requests a signature. The signed commit has a new identity.

<a name="sign-2"></a>

5. I saved the exact signed commit as the first edition's identity.

   ```sh
   REV=$(git rev-parse HEAD)
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `REV` is the signed SHA, not `DRAFT`.

<a name="sign-3"></a>

6. I displayed the signed identity.

   ```sh
   printf '%s\n' "$REV"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   Standard output excerpt:

   > ```text
   > 86c076a7ee50955d76c2caf645a73a3625184901
   > ```

<a name="accept-1"></a>

7. I selected the signed commit as the first local edition.

   ```sh
   git branch guavajam "$REV"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - The operands name the publication branch `guavajam` and its first commit `REV`.

<a name="accept-2"></a>

8. I switched to the accepted local history. Nothing has been uploaded.

   ```sh
   git switch guavajam
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   Standard error excerpt:

   > ```text
   > Switched to branch 'guavajam'
   > ```

<a name="verify"></a>

## 3. Reader copy

<a name="reader-1"></a>

1. I chose a separate directory for the reader's copy.

   ```sh
   READER="$LAB/reader"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `READER` remains distinct from `WORK`.

<a name="reader-2"></a>

2. I gave the reader a separate *clone*, a copy of the selected publication history.

   ```sh
   git clone --no-local --single-branch --branch guavajam --no-tags "$WORK" "$READER"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   Standard error excerpt:

   > ```text
   > Cloning into '/tmp/tmp.XR0jxCFsC9/reader'...
   > ```

   Notes:

   - `--no-local` uses Git transport rather than sharing local objects.
   - `--single-branch --branch guavajam` selects only the publication branch; `--no-tags` excludes tags.
   - The source and destination are the publisher and reader directories.

<a name="policy-1"></a>

3. I selected an external location for the reader's allowed-signers policy.

   ```sh
   SIGNERS="$LAB/allowed-signers"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `SIGNERS` lies outside both repositories.

<a name="policy-2"></a>

4. I explicitly authorized the disposable example key for this rehearsal.

   ```sh
   printf 'publisher namespaces="git" %s\n' "$(cat "$LAB/publisher.pub")" > "$SIGNERS"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - The line contains a principal, Git signing namespace and the public key read by `cat`.
   - `>` writes the independent policy; the private key is not copied.

<a name="verify-command"></a>

5. I used [guavajam publication-check](reference-command-publication-check.md#usage) to check the first signed revision and cite the observation.

   ```sh
   guavajam publication-check --repo "$READER" --revision "$REV" \
     --ssh-allowed-signers "$SIGNERS" --anchor observation --offline > "$LAB/citation.json"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `--repo` selects the reader's clone; `--revision` selects `REV`.
   - `--ssh-allowed-signers` supplies independent trust; `--anchor observation` identifies the passage.
   - `--offline` checks source and signature, not public delivery. `>` retains the JSON in an external file.

<a name="citation"></a>

6. I read the saved verification and citation record.

   ```sh
   cat "$LAB/citation.json"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   Standard output excerpt:

   > ```text
   > {
   >   "anchors": [
   >     "observation"
   >   ],
   >   "assets_verified": false,
   >   "citation": {
   >     "anchor": "observation",
   >     "hash_algorithm": "sha1",
   >     "manuscript": "content/manuscript.md",
   > ...
   >   "schema": "guavajam.source-citation.v1",
   >   "signer": "external-ssh-allowed-signers",
   >   "tree": "79fa67dc88433cb111bd533b51e69dfda56a08c6"
   > }
   > ```

   Notes:

   - The file identifies the exact source and passage, not acceptance on a history.

<a name="catalog-1"></a>

7. I chose a retained catalog location outside the reader's repository.

   ```sh
   CATALOG="$LAB/accepted.json"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `CATALOG` will hold the reader's independent checkpoint.

<a name="catalog-2"></a>

8. I used [guavajam catalog-export](reference-command-catalog-export.md#usage) to establish the accepted history.

   ```sh
   guavajam catalog-export --repo "$READER" --ref refs/remotes/origin/guavajam \
     --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   Standard output excerpt:

   > ```text
   > Wrote /tmp/tmp.XR0jxCFsC9/accepted.json for 1 publication(s) at 86c076a7ee50955d76c2caf645a73a3625184901
   > ```

   Notes:

   - `--ref` selects the remote-tracking publication ref; `--output` selects the retained catalog.
   - The external signer policy and catalog remained separate from the source cache.

<a name="first-catalog"></a>

9. I read the saved catalog. See [catalog format](contract-catalog.md) and [publisher trust](contract-trust.md).

   ```sh
   cat "$CATALOG"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   Standard output excerpt:

   > ```text
   > {
   >   "editions": [
   >     {
   >       "message": "Publish the observation\n",
   >       "published": "2026-12-05",
   >       "revision": "86c076a7ee50955d76c2caf645a73a3625184901",
   >       "tree": "79fa67dc88433cb111bd533b51e69dfda56a08c6"
   >     }
   >   ],
   >   "hash_algorithm": "sha1",
   >   "schema": "guavajam.catalog.v1",
   >   "tip": "86c076a7ee50955d76c2caf645a73a3625184901"
   > }
   > ```

   Notes:

   - One edition has revision `REV`; the tip also identifies `REV`.

<a name="revise"></a>

## 4. Correction

<a name="edit-1"></a>

1. I returned to the publisher to correct the note.

   ```sh
   cd "$WORK"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   > *[No stdout or stderr.]*

<a name="edit-2"></a>

2. I appended a clarification to the field note.

   ```sh
   printf '\nThe observation was made from the shore.\n' >> content/manuscript.md
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `>>` appends instead of replacing the file. There is no new edition yet.

<a name="revalidate-1"></a>

3. I staged the changed source.

   ```sh
   git add content
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   > *[No stdout or stderr.]*

<a name="revalidate-2"></a>

4. I validated the tracked source again.

   ```sh
   guavajam validate-sources
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   Standard output excerpt:

   > ```text
   > Source policy passed: 1 tracked paths checked
   > ```

<a name="revision-1"></a>

5. I signed a new commit on the publication branch, leaving the first edition intact.

   ```sh
   git commit -S -m "Clarify the observation"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   Standard output excerpt:

   > ```text
   > [guavajam 57a13b9] Clarify the observation
   >  1 file changed, 2 insertions(+)
   > ```

<a name="revision-2"></a>

6. I saved the correction's exact commit identity.

   ```sh
   NEXT=$(git rev-parse HEAD)
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `NEXT` is distinct from `REV`.

<a name="revision-3"></a>

7. I displayed the correction's identity.

   ```sh
   printf '%s\n' "$NEXT"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   Standard output excerpt:

   > ```text
   > 57a13b9931941dc02c3ee6e4f381082726c3fcd0
   > ```

<a name="fetch"></a>

8. I used [git fetch](https://git-scm.com/docs/git-fetch) to acquire the correction in the reader's repository.

   ```sh
   git -C "$READER" fetch origin refs/heads/guavajam:refs/remotes/origin/guavajam
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   Standard error excerpt:

   > ```text
   > From /tmp/tmp.XR0jxCFsC9/field-notes
   >    86c076a..57a13b9  guavajam   -> origin/guavajam
   > ```

   Notes:

   - `-C "$READER"` runs Git in the reader's directory.
   - `origin` names the publisher remote; the refspec updates the reader's remote-tracking branch, not checked-out files.

<a name="update-catalog"></a>

9. I repeated catalog export. The existing output file is the *checkpoint*: the reader’s saved record of previously accepted history.

   ```sh
   guavajam catalog-export --repo "$READER" --ref refs/remotes/origin/guavajam \
     --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   Standard output excerpt:

   > ```text
   > Wrote /tmp/tmp.XR0jxCFsC9/accepted.json for 2 publication(s) at 57a13b9931941dc02c3ee6e4f381082726c3fcd0
   > ```

<a name="updated-catalog"></a>

10. I read the updated catalog.

    ```sh
    cat "$CATALOG"
    ```

    Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

    Standard output excerpt:

    > ```text
    > {
    >   "editions": [
    >     {
    >       "message": "Publish the observation\n",
    >       "published": "2026-12-05",
    >       "revision": "86c076a7ee50955d76c2caf645a73a3625184901",
    >       "tree": "79fa67dc88433cb111bd533b51e69dfda56a08c6"
    >     },
    >     {
    > ...
    >   "hash_algorithm": "sha1",
    >   "schema": "guavajam.catalog.v1",
    >   "tip": "57a13b9931941dc02c3ee6e4f381082726c3fcd0"
    > }
    > ```

    Notes:

    - Two editions, in order: `REV` then `NEXT`. The tip is `NEXT`; the original citation still names `REV`.

<a name="continuity"></a>

## 5. Older history

<a name="retain-copy"></a>

1. I used [cp](https://www.gnu.org/software/coreutils/manual/html_node/cp-invocation.html) to save the retained catalog before attempting a *rollback*, a return to older history.

   ```sh
   cp "$CATALOG" "$LAB/retained-copy.json"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - The operands select the checkpoint and a separate comparison copy.

<a name="rollback"></a>

2. I selected the first edition as the history tip to check rejection of a rollback.

   ```sh
   guavajam catalog-export --repo "$READER" --ref "$REV" \
     --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"
   ```

   Observed exit code `1` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   Standard error excerpt:

   > ```text
   > Catalog export failed: discovery: accepted revision must remain on the first-parent history
   > ```

   Notes:

   - `--ref "$REV"` selects the older signed commit rather than the new tip.

<a name="unchanged"></a>

3. I used [cmp](https://www.gnu.org/software/diffutils/manual/html_node/Invoking-cmp.html) to compare the retained catalog with the saved copy.

   ```sh
   cmp "$CATALOG" "$LAB/retained-copy.json"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - The first operand is the current checkpoint; the second is its saved copy. Exit 0 means byte-for-byte equality.

<a name="interpretation"></a>

The reader retained two editions and rejected a rollback without changing the checkpoint. The first citation still identified the first edition. Neither signature nor continuity establishes the truth of the observation.

<a name="end"></a>

The example used its own Git identity, configuration overrides, directory and signing key. Those settings are distinct from the retained installation. The files remain outside the installation after the shell closes. [Session setup](guide-resume.md) records restoration of the installation, not restoration of these example variables.

<a name="continue"></a>

Related workflows: [Checking a publication](guide-publish.md), [Publishing with external files](guide-assets.md) and [Archiving and recovery](guide-preserve.md). Related specs and selection record: [Publication history](contract-publication.md) and [Software and evidence](guide-software.md).
