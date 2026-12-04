---
title: Example publication
abstract: Publish a field note locally, read it independently, then verify that a correction preserves the accepted history.
metadata:
  type: guided workflow
  component: guavajam
  basis: authored
  os: ubuntu 24.04
  architecture: x86-64
  shell: bash
---

<a name="metadata"></a>

<a name="start"></a>

Write a field note. Give a reader a copy. Correct the note and see what the reader can still verify.

<a name="goal"></a>

- Two signed editions, each a saved version accepted for publication.
- A citation that still identifies the first observation after a correction.
- A retained *catalog*, a record of the accepted editions, that rejects a return to older history.

<a name="limits"></a>

Begin in the dedicated tool shell from [Installation](guide-install.md#scope) or [Session setup](guide-resume.md#ready). Keep its `SETUP`, `SOFTWARE` and `CODE` values available. This workflow creates a fresh private example beside that installation. It does not require a hosting account, cloud store or existing signing key.

<a name="reading-turns"></a>

Run one numbered invocation at a time, in the same tool shell throughout. Stop on unexpected errors. *stdout* is normal command output; *stderr* carries diagnostics and sometimes progress. An *exit code* reports the outcome of a completed command. Angle brackets replace varying values; `...` marks omissions. The linked recording supplies the observations, with paths, commit IDs and terminal formatting normalized. Bracketed prose describes effects rather than terminal text. The [generated contract elements](guide-software.md#basis) describe the command declarations.

<a name="lab"></a>

## 1. Make a private draft

<a name="isolated-work"></a>

The example keeps the author’s work and the reader’s copy in separate directories on your computer. It needs no real publisher key, hosting account or external storage. A *draft* is work still being reviewed; an *edition* is a version accepted into the publication’s history.

<a name="workspace-1"></a>

1. Keep the example work and key private.

   Invoke this:

   ```bash
   umask 077
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

<a name="workspace-2"></a>

2. Create a workspace separate from the setup directory.

   Invoke this:

   ```bash
   LAB=$(mktemp -d)
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - `LAB` stores its absolute path.

<a name="workspace-3"></a>

3. Display the workspace path. Keep it to inspect the rehearsal.

   Invoke this:

   ```bash
   printf '%s\n' "$LAB"
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > <LAB>
   > ```

<a name="identity-1"></a>

4. Ignore regular Git configuration within this disposable shell.

   Invoke this:

   ```bash
   export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - `GIT_CONFIG_GLOBAL` and `GIT_CONFIG_SYSTEM` point to the empty device; ordinary config files are not modified.

<a name="identity-2"></a>

5. Give example commits an author identity.

   Invoke this:

   ```bash
   export GIT_AUTHOR_NAME="Example Author" GIT_AUTHOR_EMAIL=author@example.invalid
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - `GIT_AUTHOR_NAME` and `GIT_AUTHOR_EMAIL` identify the author, not a trusted signer.

<a name="identity-3"></a>

6. Give example commits a committer identity.

   Invoke this:

   ```bash
   export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME" GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - `GIT_COMMITTER_NAME` and `GIT_COMMITTER_EMAIL` reuse the example identity.

<a name="new-work"></a>

### Create the work

<a name="settings-1"></a>

1. Choose the destination for the publisher's new repository.

   Invoke this:

   ```bash
   WORK="$LAB/field-notes"
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - `WORK` must not already exist.

<a name="settings-2"></a>

2. Write the initializer's settings outside the new work. A literal external settings file is required even in local mode.

   Invoke this:

   ```bash
   cat > "$LAB/work.env" <<EOF
   GUAVAJAM_REPO=example/field-notes
   GUAVAJAM_TITLE=Field Notes
   GUAVAJAM_AUTHOR=Example Author
   GUAVAJAM_LANGUAGE=en
   GUAVAJAM_RIGHTS=all-rights-reserved
   GUAVAJAM_TOOL_REF=$CODE
   EOF
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - `>` writes the file; the [heredoc](https://www.gnu.org/software/bash/manual/html_node/Redirections.html) ends at EOF and expands `$CODE`.
   - Repository, title, author, language and rights describe the example; `GUAVAJAM_TOOL_REF` names the selected software commit.

<a name="initialize"></a>

3. Use [guavajam init](reference-command-init.md#usage) to create the work. A *repository* holds the source files and their saved Git history. The example already has an author identity and a new destination.

   Invoke this:

   ```bash
   guavajam init work --env "$LAB/work.env" --output "$WORK" --local
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > Initialized repository: <LAB>/field-notes
   > Local-only bootstrap: no GitHub repository or secrets were created.
   > ```

   Notice the effects of:

   - `work` selects the initializer.
   - `--env` selects the settings file; `--output` selects the new repository.
   - `--local` prevents GitHub operations. Signing and acceptance remain separate.

<a name="enter-1"></a>

4. Enter the new publisher repository.

   Invoke this:

   ```bash
   cd "$WORK"
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

<a name="enter-2"></a>

5. Use [git branch](https://git-scm.com/docs/git-branch) to inspect the current *branch*, a named line of Git history.

   Invoke this:

   ```bash
   git branch --show-current
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > guavajam
   > ```

   Notice the effects of:

   - `--show-current` prints the branch name. The setup files have a saved commit on `main`; the publication branch does not yet have a commit of its own.

<a name="composition"></a>

### Write a field note

<a name="manuscript"></a>

1. Write the field note. The *front matter*, the settings block at the beginning, describes the work. The explicit *anchor*, a named place in the text, identifies the observation. See [source declarations](reference-source-contract.md#facts) and [work source](contract-work-source.md).

   Invoke this:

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

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - The quoted heredoc delimiter writes the text literally; `>` replaces the starter manuscript.

<a name="stage-1"></a>

2. Use [git add](https://git-scm.com/docs/git-add) to *stage* the source: select the changes you want in the next saved revision.

   Invoke this:

   ```bash
   git add content
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - `content` selects the work's source tree rather than the whole checkout.

<a name="stage-2"></a>

3. Use [git ls-files](https://git-scm.com/docs/git-ls-files) to see tracked paths.

   Invoke this:

   ```bash
   git ls-files content
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > content/manuscript.md
   > ```

   Notice the effects of:

   - `content` restricts the listing to source.

<a name="validate"></a>

4. Use [guavajam validate-sources](reference-command-validate-sources.md#usage) to check the tracked source's working-tree files.

   Invoke this:

   ```bash
   guavajam validate-sources
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > Source policy passed: 1 tracked paths checked
   > ```

<a name="draft-1"></a>

5. Use [git switch](https://git-scm.com/docs/git-switch) to create a draft branch before accepting any edition.

   Invoke this:

   ```bash
   git switch -c draft
   ```

   Expect exit code `0` with stderr like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > Switched to a new branch 'draft'
   > ```

   Notice the effects of:

   - `-c draft` creates and selects the new branch.

<a name="draft-2"></a>

6. Use [git commit](https://git-scm.com/docs/git-commit) to save an unsigned draft. A *commit* records the selected files and their place in Git history.

   Invoke this:

   ```bash
   git commit --no-gpg-sign -m "Record the observation"
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > [draft (root-commit) <draft short SHA>] Record the observation
   >  1 file changed, 12 insertions(+)
   >  create mode 100644 content/manuscript.md
   > ```

   Notice the effects of:

   - `--no-gpg-sign` makes the commit unsigned; `-m` supplies its message.

<a name="draft-id-1"></a>

7. Save the exact identity of the draft commit.

   Invoke this:

   ```bash
   DRAFT=$(git rev-parse HEAD)
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - `DRAFT` receives the full SHA.

<a name="draft-id-2"></a>

8. Display the draft identity.

   Invoke this:

   ```bash
   printf '%s\n' "$DRAFT"
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > <DRAFT>
   > ```

<a name="prepare"></a>

9. Use [guavajam publication-prepare](reference-command-publication-prepare.md#usage) to qualify the committed draft. Preparation includes private asset qualification; a text-only work needs no storage credentials.

   Invoke this:

   ```bash
   guavajam publication-prepare --revision "$DRAFT"
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > ...
   >   "assets": [],
   >   "assets_verified": true,
   > ...
   >   "public_delivery_verified": false,
   > ...
   >   "revision": "<DRAFT>",
   > ...
   > ```

   Notice the effects of:

   - `--revision "$DRAFT"` selects that exact commit rather than moving working-tree bytes.
   - Empty assets and false public-delivery verification are expected. Preparation is not signing or acceptance.

<a name="accept"></a>

## 2. Accept the first edition

<a name="support"></a>

For more complex source, see [supporting documents](contract-supporting.md), [media](contract-media.md), [resource export](reference-command-resources.md) and [source declarations](reference-source-contract.md#facts).

<a name="key"></a>

1. Use [ssh-keygen](https://man.openbsd.org/ssh-keygen) to create a disposable publisher key outside the work. Its private part makes a *digital signature*, a mark others can check with the public part. This example key has no passphrase; use it only for this disposable exercise.

   Invoke this:

   ```bash
   ssh-keygen -q -t ed25519 -N '' -f "$LAB/publisher"
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - `-q` suppresses progress; `-t ed25519` selects the key type.
   - `-N ''` sets an empty passphrase for the rehearsal; `-f` selects the private key path. The public key ends in .pub.

<a name="signing-config-1"></a>

2. Use [git config](https://git-scm.com/docs/git-config) to select SSH signatures for this repository.

   Invoke this:

   ```bash
   git config --local gpg.format ssh
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - `--local` limits the change to this repository; `gpg.format ssh` selects the signature format.

<a name="signing-config-2"></a>

3. Select the disposable signing key.

   Invoke this:

   ```bash
   git config --local user.signingkey "$LAB/publisher"
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - `user.signingkey` points to the private key outside the work.

<a name="sign-1"></a>

4. Sign the still-private draft. Never amend an accepted edition.

   Invoke this:

   ```bash
   git commit --amend -S -m "Publish the observation"
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > [draft <first short SHA>] Publish the observation
   > ...
   > ```

   Notice the effects of:

   - `--amend` replaces only the unpublished commit; `-S` requests a signature. The signed commit has a new identity.

<a name="sign-2"></a>

5. Save the exact signed commit as the first edition's identity.

   Invoke this:

   ```bash
   REV=$(git rev-parse HEAD)
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - `REV` is the signed SHA, not `DRAFT`.

<a name="sign-3"></a>

6. Display the signed identity.

   Invoke this:

   ```bash
   printf '%s\n' "$REV"
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > <REV>
   > ```

<a name="accept-1"></a>

7. Select the signed commit as the first local edition.

   Invoke this:

   ```bash
   git branch guavajam "$REV"
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - The operands name the publication branch `guavajam` and its first commit `REV`.

<a name="accept-2"></a>

8. Switch to the accepted local history. Nothing has been uploaded.

   Invoke this:

   ```bash
   git switch guavajam
   ```

   Expect exit code `0` with stderr like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > Switched to branch 'guavajam'
   > ```

<a name="verify"></a>

## 3. Become a reader

<a name="reader-1"></a>

1. Choose a separate directory for the reader's copy.

   Invoke this:

   ```bash
   READER="$LAB/reader"
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - `READER` remains distinct from `WORK`.

<a name="reader-2"></a>

2. Give the reader a separate *clone*, a copy of the selected publication history.

   Invoke this:

   ```bash
   git clone --no-local --single-branch --branch guavajam --no-tags "$WORK" "$READER"
   ```

   Expect exit code `0` with stderr like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > Cloning into '<LAB>/reader'...
   > ```

   Notice the effects of:

   - `--no-local` uses Git transport rather than sharing local objects.
   - `--single-branch --branch guavajam` selects only the publication branch; `--no-tags` excludes tags.
   - The source and destination are the publisher and reader directories.

<a name="policy-1"></a>

3. Choose an external location for the reader's allowed-signers policy. A real reader obtains the public key independently.

   Invoke this:

   ```bash
   SIGNERS="$LAB/allowed-signers"
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - `SIGNERS` lies outside both repositories.

<a name="policy-2"></a>

4. Explicitly authorize the disposable example key for this rehearsal.

   Invoke this:

   ```bash
   printf 'publisher namespaces="git" %s\n' "$(cat "$LAB/publisher.pub")" > "$SIGNERS"
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - The line contains a principal, Git signing namespace and the public key read by `cat`.
   - `>` writes the independent policy; the private key is not copied.

<a name="verify-command"></a>

5. Use [guavajam publication-check](reference-command-publication-check.md#usage) to check the first signed revision and cite the observation.

   Invoke this:

   ```bash
   guavajam publication-check --repo "$READER" --revision "$REV" \
     --ssh-allowed-signers "$SIGNERS" --anchor observation --offline > "$LAB/citation.json"
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - `--repo` selects the reader's clone; `--revision` selects `REV`.
   - `--ssh-allowed-signers` supplies independent trust; `--anchor observation` identifies the passage.
   - `--offline` checks source and signature, not public delivery. `>` retains the JSON in an external file.

<a name="citation"></a>

6. Read the saved verification and citation record.

   Invoke this:

   ```bash
   cat "$LAB/citation.json"
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > ...
   >   "assets_verified": false,
   > ...
   >     "anchor": "observation",
   > ...
   >     "revision": "<REV>",
   > ...
   >   "revision": "<REV>",
   > ...
   > ```

   Notice the effects of:

   - The file identifies the exact source and passage, not acceptance on a history.

<a name="catalog-1"></a>

7. Choose a retained catalog location outside the reader's repository.

   Invoke this:

   ```bash
   CATALOG="$LAB/accepted.json"
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - `CATALOG` will hold the reader's independent checkpoint.

<a name="catalog-2"></a>

8. Use [guavajam catalog-export](reference-command-catalog-export.md#usage) to establish the accepted history.

   Invoke this:

   ```bash
   guavajam catalog-export --repo "$READER" --ref refs/remotes/origin/guavajam \
     --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > Wrote <LAB>/accepted.json for 1 publication(s) at <REV>
   > ```

   Notice the effects of:

   - `--ref` selects the remote-tracking publication ref; `--output` selects the retained catalog.
   - Keep the external signer policy and this catalog separate from the source cache.

<a name="first-catalog"></a>

9. Read the saved catalog. See [catalog format](contract-catalog.md) and [publisher trust](contract-trust.md).

   Invoke this:

   ```bash
   cat "$CATALOG"
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > ...
   >   "editions": [
   > ...
   >       "message": "Publish the observation\n",
   > ...
   >       "revision": "<REV>",
   > ...
   >   "tip": "<REV>"
   > ...
   > ```

   Notice the effects of:

   - One edition has revision `REV`; the tip also identifies `REV`.

<a name="revise"></a>

## 4. Correct the note

<a name="edit-1"></a>

1. Return to the publisher to correct the note.

   Invoke this:

   ```bash
   cd "$WORK"
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

<a name="edit-2"></a>

2. Append a clarification to the field note.

   Invoke this:

   ```bash
   printf '\nThe observation was made from the shore.\n' >> content/manuscript.md
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - `>>` appends instead of replacing the file. There is no new edition yet.

<a name="revalidate-1"></a>

3. Stage the changed source.

   Invoke this:

   ```bash
   git add content
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

<a name="revalidate-2"></a>

4. Validate the tracked source again.

   Invoke this:

   ```bash
   guavajam validate-sources
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > Source policy passed: 1 tracked paths checked
   > ```

<a name="revision-1"></a>

5. Sign a new commit on the publication branch, leaving the first edition intact.

   Invoke this:

   ```bash
   git commit -S -m "Clarify the observation"
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > [guavajam <next short SHA>] Clarify the observation
   >  1 file changed, 2 insertions(+)
   > ```

<a name="revision-2"></a>

6. Save the correction's exact commit identity.

   Invoke this:

   ```bash
   NEXT=$(git rev-parse HEAD)
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - `NEXT` is distinct from `REV`.

<a name="revision-3"></a>

7. Display the correction's identity.

   Invoke this:

   ```bash
   printf '%s\n' "$NEXT"
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > <NEXT>
   > ```

<a name="fetch"></a>

8. Use [git fetch](https://git-scm.com/docs/git-fetch) to acquire the correction in the reader's repository.

   Invoke this:

   ```bash
   git -C "$READER" fetch origin refs/heads/guavajam:refs/remotes/origin/guavajam
   ```

   Expect exit code `0` with stderr like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > From <LAB>/field-notes
   >    <first short SHA>..<next short SHA>  guavajam   -> origin/guavajam
   > ```

   Notice the effects of:

   - `-C "$READER"` runs Git in the reader's directory.
   - `origin` names the publisher remote; the refspec updates the reader's remote-tracking branch, not checked-out files.

<a name="update-catalog"></a>

9. Repeat catalog export. The existing output file is the *checkpoint*: the reader’s saved record of previously accepted history.

   Invoke this:

   ```bash
   guavajam catalog-export --repo "$READER" --ref refs/remotes/origin/guavajam \
     --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > Wrote <LAB>/accepted.json for 2 publication(s) at <NEXT>
   > ```

<a name="updated-catalog"></a>

10. Read the updated catalog.

    Invoke this:

    ```bash
    cat "$CATALOG"
    ```

    Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

    > ```text
    > ...
    >   "editions": [
    > ...
    >       "message": "Publish the observation\n",
    > ...
    >       "revision": "<REV>",
    > ...
    >       "message": "Clarify the observation\n",
    > ...
    >       "revision": "<NEXT>",
    > ...
    >   "tip": "<NEXT>"
    > ...
    > ```

    Notice the effects of:

    - Two editions, in order: `REV` then `NEXT`. The tip is `NEXT`; the original citation still names `REV`.

<a name="continuity"></a>

## 5. Try returning to older history

<a name="retain-copy"></a>

1. Use [cp](https://www.gnu.org/software/coreutils/manual/html_node/cp-invocation.html) to save the retained catalog before attempting a *rollback*, a return to older history.

   Invoke this:

   ```bash
   cp "$CATALOG" "$LAB/retained-copy.json"
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - The operands select the checkpoint and a separate comparison copy.

<a name="rollback"></a>

2. Ask for the first edition as the selected history. This time rejection is the intended result.

   Invoke this:

   ```bash
   guavajam catalog-export --repo "$READER" --ref "$REV" \
     --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"
   ```

   Expect exit code `1` with stderr like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > Catalog export failed: discovery: accepted revision must remain on the first-parent history
   > ```

   Notice the effects of:

   - `--ref "$REV"` selects the older signed commit rather than the new tip. If export succeeds instead, stop and investigate.

<a name="unchanged"></a>

3. Use [cmp](https://www.gnu.org/software/diffutils/manual/html_node/Invoking-cmp.html) to compare the retained catalog with the saved copy.

   Invoke this:

   ```bash
   cmp "$CATALOG" "$LAB/retained-copy.json"
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - The first operand is the current checkpoint; the second is its saved copy. Exit 0 means byte-for-byte equality.

<a name="interpretation"></a>

The reader has retained two editions and rejected a rollback without changing the checkpoint. The first citation still identifies the first edition. Neither signature nor continuity proves the observation true.

<a name="end"></a>

Keep `LAB` and the displayed paths and commit IDs while you inspect this example. Before working with real material, leave both dedicated shells and open a fresh terminal. The exercise's sample Git identity and configuration overrides would otherwise remain active. Use [Session setup](guide-resume.md) in that fresh terminal. This restores the installation only; it does not restore this example's variables or start it halfway through. The files remain after the shell closes. To repeat the exercise, start here again with a new example directory. Remove the old example directory and its disposable key when you no longer need them. Keep `SETUP` for other workflows.

<a name="continue"></a>

Next: [Checking a publication](guide-publish.md), [add external assets](guide-assets.md), or [preserve an edition](guide-preserve.md). See [publication history](contract-publication.md) and [software and releases](guide-software.md).
