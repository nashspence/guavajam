---
title: Optional tools
abstract: Add the website generator or conversation extractor to a retained core installation, then check its command.
metadata:
  type: guided workflow
  component: ["guavajam", "a-guavajam-static-website-generator", "a-chatgpt-conversation-archive-gfm-extractor", "a-chatgpt-conversation-archiver-browser-extension"]
  basis: authored
  os: ubuntu 24.04
  architecture: x86-64
  shell: bash
---

<a name="metadata"></a>

<a name="start"></a>

Start in the checked tool shell from [Installation](guide-install.md#scope) or [Session setup](guide-resume.md#ready). Keep `SOFTWARE` set to that reviewed checkout. This workflow adds a selected command to the same installation; it does not publish a work or upload a conversation.

<a name="reading-turns"></a>

Run the first directory-change step, then follow the section for the tools you want. Each command shows an observation from the linked run. `0` is a successful *exit code*, the outcome reported by a completed command. *stdout* is normal output; *stderr* often carries progress as well as errors. Angle brackets replace varying paths and `...` marks omissions. Stop on unexpected failures, and check that each located command belongs to your retained checkout.

<a name="optional-components"></a>

## Choose the tools you need

<a name="selection"></a>

Choose one package selection below. Use the generator to make reading views, the extractor to prepare private conversation text for review, or the combined selection when you need both. A *package* is an installable piece of software. A sync updates the installation to your selection and can remove unselected packages. The recorded run tried the selections in order, so its extractor output includes removal of the generator; your changes depend on what is already installed.

<a name="optional-cwd"></a>

1. Return to the reviewed software checkout before selecting optional packages.

   Invoke this:

   ```sh
   cd "$SOFTWARE"
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

<a name="install-generator"></a>

### Add the website generator

<a name="generator-command"></a>

1. Use [uv sync](https://docs.astral.sh/uv/reference/cli/#uv-sync) through mise to add the optional website generator. This is an alternative to the extractor-only selection below.

   Invoke this:

   ```sh
   mise exec -- uv sync --locked --package guavajam \
     --package a-guavajam-static-website-generator --no-dev
   ```

   Expect exit code `0` with stderr like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > ...
   >  + a-guavajam-static-website-generator==0.1.0 (from file://<SOFTWARE>/some-implementations/a-guavajam-static-website-generator)
   > ```

   Notice the effects of:

   - `--locked` rejects a required lock change; `--no-dev` omits development dependencies.
   - The two `--package` arguments retain the core and select the generator.

<a name="generator-check-1"></a>

2. Use Bash [command](https://www.gnu.org/software/bash/manual/html_node/Bash-Builtins.html) to locate the installed generator.

   Invoke this:

   ```sh
   command -v a-guavajam-static-website-generator
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > <SOFTWARE>/.venv/bin/a-guavajam-static-website-generator
   > ```

   Notice the effects of:

   - `-v` reports its executable path, which must be inside the retained checkout.

<a name="generator-check-2"></a>

3. Read the [site command](reference-generator-site.md#usage) help.

   Invoke this:

   ```sh
   a-guavajam-static-website-generator site --help
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > usage: a-guavajam-static-website-generator [-h] --repo REPO [--ref REF]
   > ...
   > ```

   Notice the effects of:

   - `site` selects history-to-site; `--help` displays usage. Continue with [reading and discovery](guide-read.md).

<a name="install-extractor"></a>

### Add the conversation extractor

<a name="extractor-command"></a>

1. Select the private conversation extractor instead. If both consumers are needed, use the combined selection below.

   Invoke this:

   ```sh
   mise exec -- uv sync --locked --package guavajam \
     --package a-chatgpt-conversation-archive-gfm-extractor --no-dev
   ```

   Expect exit code `0` with stderr like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > ...
   >  + a-chatgpt-conversation-archive-gfm-extractor==0.1.0 (from file://<SOFTWARE>/some-implementations/a-chatgpt-conversation-archive-gfm-extractor)
   >  - a-guavajam-static-website-generator==0.1.0 (from file://<SOFTWARE>/some-implementations/a-guavajam-static-website-generator)
   > ```

   Notice the effects of:

   - The two `--package` arguments retain the core and select the extractor; uv may remove the unselected generator.

<a name="extractor-check-1"></a>

2. Locate the installed extractor.

   Invoke this:

   ```sh
   command -v a-chatgpt-conversation-archive-gfm-extractor
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > <SOFTWARE>/.venv/bin/a-chatgpt-conversation-archive-gfm-extractor
   > ```

<a name="extractor-check-2"></a>

3. Read the [extractor command](reference-extractor.md#usage) help.

   Invoke this:

   ```sh
   a-chatgpt-conversation-archive-gfm-extractor --help
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > usage: a-chatgpt-conversation-archive-gfm-extractor [-h]
   > ...
   > ```

   Notice the effects of:

   - `--help` describes accepted inputs and output. Continue with [conversation review](guide-conversations.md).

<a name="both-consumers"></a>

### Keep both Python consumers

<a name="both-command"></a>

1. Select all three Python packages together if you need both optional consumers.

   Invoke this:

   ```sh
   mise exec -- uv sync --locked --package guavajam \
     --package a-guavajam-static-website-generator \
     --package a-chatgpt-conversation-archive-gfm-extractor --no-dev
   ```

   Expect exit code `0` with stderr like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > ...
   >  + a-guavajam-static-website-generator==0.1.0 (from file://<SOFTWARE>/some-implementations/a-guavajam-static-website-generator)
   > ```

   Notice the effects of:

   - Repeated `--package` arguments keep both consumers and the core.

<a name="both-check-1"></a>

2. Check that the generator remains installed.

   Invoke this:

   ```sh
   command -v a-guavajam-static-website-generator
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > <SOFTWARE>/.venv/bin/a-guavajam-static-website-generator
   > ```

<a name="both-check-2"></a>

3. Check that the extractor remains installed.

   Invoke this:

   ```sh
   command -v a-chatgpt-conversation-archive-gfm-extractor
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > <SOFTWARE>/.venv/bin/a-chatgpt-conversation-archive-gfm-extractor
   > ```

<a name="browser-setup"></a>

The browser archiver is independent of these Python installations. Follow [native capture](contract-capture.md) and its distribution reference for its separate build. The core installation does not require Node.

<a name="ready"></a>

## Use the selected tool

<a name="result"></a>

With the command installed and its help displayed, continue to [read and discover works](guide-read.md) or [review a conversation](guide-conversations.md). Both workflows ask for their own source and output paths. A later package sync must include every optional package you want to keep. The [distribution declarations](reference-distributions.md) identify each tool’s version and runtime requirements.
