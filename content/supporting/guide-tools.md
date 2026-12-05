---
title: Optional tools
abstract: "Selection of optional packages in the retained installation."
metadata:
  type: workflow
  component: ["guavajam", "a-guavajam-static-website-generator", "a-chatgpt-conversation-archive-gfm-extractor", "a-chatgpt-conversation-archiver-browser-extension"]
  basis: authored
  architecture: "x86-64"
  os: "ubuntu 24.04"
  shell: "dash"
---

<a name="metadata"></a>

<a name="start"></a>

I used a coding agent to add optional packages in the retained minimal-container installation from [Installation](guide-install.md#scope) and [Session setup](guide-resume.md#ready). The resumed dash script invoked a recorder-created optional-tool script. `SOFTWARE` named the same exact reviewed checkout. No work was published and no conversation was uploaded.

<a name="reading-turns"></a>

The numbered command groups and their completed exit codes come from the linked fresh recording. *stdout* is normal output; *stderr* carries diagnostics, progress and prompts. The recorder supplied the input files and retained both streams, including empty ones. Angle brackets normalize varying paths or identities, `...` marks omitted lines or line endings, and terminal color codes are removed from excerpts; line-end whitespace is trimmed. The linked receipt retains the complete unnormalized streams. Script-backed shell transitions are completed script calls; no separate interactive prompt was observed.

<a name="optional-components"></a>

## Package selection

<a name="selection"></a>

A *package* is an installable piece of software. The recorded run selected the generator, then the extractor, then both. The extractor selection removed the unselected generator. A package sync updates the installation to the selected packages.

<a name="optional-cwd"></a>

1. I returned to the reviewed software checkout before selecting optional packages.

   ```sh
   cd "$SOFTWARE"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   > *[No stdout or stderr.]*

<a name="install-generator"></a>

### Website generator

<a name="generator-command"></a>

1. I added the optional website generator with [uv sync](https://docs.astral.sh/uv/reference/cli/#uv-sync).

   ```sh
   mise exec -- uv sync --locked --package guavajam \
     --package a-guavajam-static-website-generator --no-dev
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard error excerpt:

   > ```text
   > Resolved 17 packages in 0.93ms
   >    Building a-guavajam-static-website-generator @ file://<SOFTWARE>/some-implementations/a-guavajam-static-website-generator
   >       Built a-guavajam-static-website-generator @ file://<SOFTWARE>/some-implementations/a-guavajam-static-website-generator
   > Prepared 1 package in 422ms
   > Installed 1 package in 2ms
   >  + a-guavajam-static-website-generator==0.1.0 (from file://<SOFTWARE>/some-implementations/a-guavajam-static-website-generator)
   > ```

   Notes:

   - `--locked` rejects a required lock change; `--no-dev` omits development dependencies.
   - The two `--package` arguments retain the core and select the generator.

<a name="generator-check-1"></a>

2. I used shell [command](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html) to locate the installed generator.

   ```sh
   command -v a-guavajam-static-website-generator
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard output excerpt:

   > ```text
   > <SOFTWARE>/.venv/bin/a-guavajam-static-website-generator
   > ```

   Notes:

   - `-v` reports its executable path, which was inside the retained checkout.

<a name="generator-check-2"></a>

3. I read the [site command](reference-generator-site.md#usage) help.

   ```sh
   a-guavajam-static-website-generator site --help
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard output excerpt:

   > ```text
   > usage: a-guavajam-static-website-generator [-h] --repo REPO [--ref REF]
   >                                            --output OUTPUT
   >                                            [--site-origin SITE_ORIGIN]
   >                                            [--previous-catalog PREVIOUS_CATALOG]
   >                                            (--trusted-gpg-fingerprint TRUSTED_GPG_FINGERPRINT | --ssh-allowed-signers SSH_ALLOWED_SIGNERS)
   >
   > Derive a script-free edition directory from one independently verified work.
   >
   > options:
   > ...
   > publication history. Supply Git, pinned Pandoc and external signer policy. The
   > build verifies source history; public asset delivery is checked separately.
   > Output is a new directory; use a separately retained catalog to establish
   > continuity.
   > ```

   Notes:

   - `site` selects history-to-site; `--help` displays usage. [Website generation and search](guide-read.md) records use of the generator.

<a name="install-extractor"></a>

### Conversation extractor

<a name="extractor-command"></a>

1. I selected the conversation extractor instead.

   ```sh
   mise exec -- uv sync --locked --package guavajam \
     --package a-chatgpt-conversation-archive-gfm-extractor --no-dev
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard error excerpt:

   > ```text
   > Resolved 17 packages in 0.84ms
   >    Building a-chatgpt-conversation-archive-gfm-extractor @ file://<SOFTWARE>/some-implementations/a-chatgpt-conversation-archive-gfm-extractor
   >       Built a-chatgpt-conversation-archive-gfm-extractor @ file://<SOFTWARE>/some-implementations/a-chatgpt-conversation-archive-gfm-extractor
   > Prepared 1 package in 422ms
   > Uninstalled 1 package in 1ms
   > Installed 1 package in 2ms
   >  + a-chatgpt-conversation-archive-gfm-extractor==0.1.0 (from file://<SOFTWARE>/some-implementations/a-chatgpt-conversation-archive-gfm-extractor)
   >  - a-guavajam-static-website-generator==0.1.0 (from file://<SOFTWARE>/some-implementations/a-guavajam-static-website-generator)
   > ```

   Notes:

   - The two `--package` arguments retain the core and select the extractor; uv may remove the unselected generator.

<a name="extractor-check-1"></a>

2. I located the installed extractor.

   ```sh
   command -v a-chatgpt-conversation-archive-gfm-extractor
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard output excerpt:

   > ```text
   > <SOFTWARE>/.venv/bin/a-chatgpt-conversation-archive-gfm-extractor
   > ```

<a name="extractor-check-2"></a>

3. I read the [extractor command](reference-extractor.md#usage) help.

   ```sh
   a-chatgpt-conversation-archive-gfm-extractor --help
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard output excerpt:

   > ```text
   > usage: a-chatgpt-conversation-archive-gfm-extractor [-h]
   >                                                     (--list | --conversation CONVERSATION)
   >                                                     [--tip TIP]
   >                                                     [--output OUTPUT]
   >                                                     [--metadata METADATA]
   >                                                     source
   >
   > Convert one selected ChatGPT export branch to private GFM for review and
   > redaction.
   > ...
   > native archive or conversations JSON; --list reports available IDs. Extraction
   > needs a selected ID and a new .md file in an existing directory outside Git
   > worktrees. Optional --tip selects an actual node and --metadata supplies a
   > local literal YAML map. Review/redact before publication.
   > ```

   Notes:

   - `--help` describes accepted inputs and output. [Conversation records](guide-conversations.md) records use of the extractor.

<a name="both-consumers"></a>

### Combined selection

<a name="both-command"></a>

1. I selected the three Python packages together.

   ```sh
   mise exec -- uv sync --locked --package guavajam \
     --package a-guavajam-static-website-generator \
     --package a-chatgpt-conversation-archive-gfm-extractor --no-dev
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard error excerpt:

   > ```text
   > Resolved 17 packages in 0.87ms
   > Installed 1 package in 2ms
   >  + a-guavajam-static-website-generator==0.1.0 (from file://<SOFTWARE>/some-implementations/a-guavajam-static-website-generator)
   > ```

   Notes:

   - Repeated `--package` arguments keep both consumers and the core.

<a name="both-check-1"></a>

2. I checked that the generator remains installed.

   ```sh
   command -v a-guavajam-static-website-generator
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard output excerpt:

   > ```text
   > <SOFTWARE>/.venv/bin/a-guavajam-static-website-generator
   > ```

<a name="both-check-2"></a>

3. I checked that the extractor remains installed.

   ```sh
   command -v a-chatgpt-conversation-archive-gfm-extractor
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard output excerpt:

   > ```text
   > <SOFTWARE>/.venv/bin/a-chatgpt-conversation-archive-gfm-extractor
   > ```

<a name="browser-setup"></a>

The browser archiver is independent of these Python installations. [Native capture](contract-capture.md) and the distribution spec describe its separate build. The core installation does not require Node.

<a name="ready"></a>

## Installed commands

<a name="result"></a>

The final selection retained both optional Python commands. [Website generation and search](guide-read.md) uses the generator; [Conversation records](guide-conversations.md) uses the extractor. The [distribution declarations](reference-distributions.md) state the version and runtime requirements.
