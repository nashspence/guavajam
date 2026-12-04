---
title: Optional tools
abstract: "Selection of optional packages in the retained installation."
metadata:
  type: workflow
  component: ["guavajam", "a-guavajam-static-website-generator", "a-chatgpt-conversation-archive-gfm-extractor", "a-chatgpt-conversation-archiver-browser-extension"]
  basis: authored
  os: ubuntu 24.04
  architecture: x86-64
  shell: bash
---

<a name="metadata"></a>

<a name="start"></a>

I used a coding agent to add optional packages to the installation from [Installation](guide-install.md#scope) and [Session setup](guide-resume.md#ready). `SOFTWARE` named the reviewed checkout. No work was published and no conversation was uploaded.

<a name="reading-turns"></a>

The numbered invocations and responses are from the linked recording. *stdout* is normal command output; *stderr* carries diagnostics and progress. An *exit code* reports the outcome of a completed command; `0` normally means success. Angle brackets replace varying values, `...` marks omissions, and bracketed prose describes effects rather than terminal text. The retained record normalizes paths, commit IDs and terminal formatting.

<a name="optional-components"></a>

## Package selection

<a name="selection"></a>

A *package* is an installable piece of software. The recorded run selected the generator, then the extractor, then both. The extractor selection removed the unselected generator. A package sync updates the installation to the selected packages.

<a name="optional-cwd"></a>

1. I returned to the reviewed software checkout before selecting optional packages.

   ```sh
   cd "$SOFTWARE"
   ```

   Observed exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

<a name="install-generator"></a>

### Website generator

<a name="generator-command"></a>

1. I added the optional website generator with [uv sync](https://docs.astral.sh/uv/reference/cli/#uv-sync).

   ```sh
   mise exec -- uv sync --locked --package guavajam \
     --package a-guavajam-static-website-generator --no-dev
   ```

   Observed exit code `0` with stderr like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > ...
   >  + a-guavajam-static-website-generator==0.1.0 (from file://<SOFTWARE>/some-implementations/a-guavajam-static-website-generator)
   > ```

   Notes:

   - `--locked` rejects a required lock change; `--no-dev` omits development dependencies.
   - The two `--package` arguments retain the core and select the generator.

<a name="generator-check-1"></a>

2. I used Bash [command](https://www.gnu.org/software/bash/manual/html_node/Bash-Builtins.html) to locate the installed generator.

   ```sh
   command -v a-guavajam-static-website-generator
   ```

   Observed exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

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

   Observed exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > usage: a-guavajam-static-website-generator [-h] --repo REPO [--ref REF]
   > ...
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

   Observed exit code `0` with stderr like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > ...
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

   Observed exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > <SOFTWARE>/.venv/bin/a-chatgpt-conversation-archive-gfm-extractor
   > ```

<a name="extractor-check-2"></a>

3. I read the [extractor command](reference-extractor.md#usage) help.

   ```sh
   a-chatgpt-conversation-archive-gfm-extractor --help
   ```

   Observed exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > usage: a-chatgpt-conversation-archive-gfm-extractor [-h]
   > ...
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

   Observed exit code `0` with stderr like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > ...
   >  + a-guavajam-static-website-generator==0.1.0 (from file://<SOFTWARE>/some-implementations/a-guavajam-static-website-generator)
   > ```

   Notes:

   - Repeated `--package` arguments keep both consumers and the core.

<a name="both-check-1"></a>

2. I checked that the generator remains installed.

   ```sh
   command -v a-guavajam-static-website-generator
   ```

   Observed exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > <SOFTWARE>/.venv/bin/a-guavajam-static-website-generator
   > ```

<a name="both-check-2"></a>

3. I checked that the extractor remains installed.

   ```sh
   command -v a-chatgpt-conversation-archive-gfm-extractor
   ```

   Observed exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > <SOFTWARE>/.venv/bin/a-chatgpt-conversation-archive-gfm-extractor
   > ```

<a name="browser-setup"></a>

The browser archiver is independent of these Python installations. [Native capture](contract-capture.md) and the distribution specification describe its separate build. The core installation does not require Node.

<a name="ready"></a>

## Installed commands

<a name="result"></a>

The final selection retained both optional Python commands. [Website generation and search](guide-read.md) uses the generator; [Conversation records](guide-conversations.md) uses the extractor. The [distribution declarations](reference-distributions.md) state the version and runtime requirements.
