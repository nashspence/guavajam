---
title: Software, reference and release evidence
abstract: Select applicable software, restore a reviewed tool environment and distinguish generated declarations from authored explanation.
metadata:
  Component:
  - guavajam
  - a-guavajam-static-website-generator
  - a-chatgpt-conversation-archiver-browser-extension
  - a-chatgpt-conversation-archive-gfm-extractor
  Basis: Authored
---

<a name="metadata"></a>

<a name="choose"></a>

## Begin with the software you intend to use

<a name="identity"></a>

The [distribution reference](reference-distributions.md#versions) identifies versions and runtimes. Select the exact software revision from retained release evidence or the [reference manifest](../manuscript.md#software). Package version, format identifier and documentation edition identify different things. See [release evidence](contract-release.md).

<a name="install"></a>

## Prepare a reviewed checkout

<a name="prerequisite"></a>

Follow [the first-work setup](guide-compose.md#setup) through [the tool checks](guide-compose.md#check-tools). No example publication is necessary to install the core.

<a name="reading-turns"></a>

Run one invocation at a time. Angle brackets replace varying values; `...` marks omitted output. Bracketed prose describes effects rather than invented terminal text. Stop on unexpected failures.

<a name="resume"></a>

### Return to an existing setup

<a name="resume-shell"></a>

1. If you kept the setup directory, open a fresh Terminal and use [Bash](https://www.gnu.org/software/bash/manual/html_node/Invoking-Bash.html).

   Invoke this:

   ```sh
   bash --noprofile --norc
   ```

   Expect a new Bash prompt (interactive transition; the invocation has not exited):

   > *[A new interactive Bash session begins.]*

   Notice the effects of:

   - `--noprofile --norc` avoids startup files.

<a name="resume-input-1"></a>

2. Use [read](https://www.gnu.org/software/bash/manual/html_node/Bash-Builtins.html) to recover the absolute setup path you retained.

   Invoke this:

   ```sh
   read -r -p 'Existing setup directory (absolute path): ' SETUP
   ```

   Expect this interactive prompt, then exit code `0` after entering your value ([recorded status](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[Prompt: Existing setup directory (absolute path): Enter the requested value.]*

   Notice the effects of:

   - `-r` preserves backslashes; `-p` shows the prompt; `SETUP` stores the path.

<a name="resume-input-2"></a>

3. Supply the exact reviewed software SHA from your retained evidence.

   Invoke this:

   ```sh
   read -r -p 'Exact reviewed software commit SHA: ' CODE
   ```

   Expect this interactive prompt, then exit code `0` after entering your value ([recorded status](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[Prompt: Exact reviewed software commit SHA: Enter the requested value.]*

   Notice the effects of:

   - `CODE` stores the full SHA.

<a name="resume-input-3"></a>

4. Recover the checkout path.

   Invoke this:

   ```sh
   SOFTWARE="$SETUP/guavajam"
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - `SOFTWARE` expands to the checkout inside `SETUP`.

<a name="resume-input-4"></a>

5. Use [cd](https://www.gnu.org/software/bash/manual/html_node/Bourne-Shell-Builtins.html) to enter the retained checkout.

   Invoke this:

   ```sh
   cd "$SOFTWARE"
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

<a name="resume-input-5"></a>

6. Use [git rev-parse](https://git-scm.com/docs/git-rev-parse) to verify the checkout before using it.

   Invoke this:

   ```sh
   git rev-parse HEAD
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > <CODE>
   > ```

   Notice the effects of:

   - `HEAD` must equal `CODE`. Stop on a different identity.

<a name="resume-env-1"></a>

7. Restore the isolated [mise directories](https://mise.jdx.dev/directories.html) with Bash [export](https://www.gnu.org/software/bash/manual/html_node/Bourne-Shell-Builtins.html).

   Invoke this:

   ```sh
   export MISE_DATA_DIR="$SETUP/mise/data"
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - `MISE_DATA_DIR` identifies installed tools.

<a name="resume-env-2"></a>

8. Restore the configuration path.

   Invoke this:

   ```sh
   export MISE_CONFIG_DIR="$SETUP/mise/config"
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - `MISE_CONFIG_DIR` selects retained configuration.

<a name="resume-env-3"></a>

9. Restore the cache path.

   Invoke this:

   ```sh
   export MISE_CACHE_DIR="$SETUP/mise/cache"
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - `MISE_CACHE_DIR` selects the retained cache.

<a name="resume-env-4"></a>

10. Restore the trust and state path.

    Invoke this:

    ```sh
    export MISE_STATE_DIR="$SETUP/mise/state"
    ```

    Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

    > *[No terminal output.]*

    Notice the effects of:

    - `MISE_STATE_DIR` selects local state.

<a name="resume-env-5"></a>

11. Keep Node excluded for the core Python tools.

    Invoke this:

    ```sh
    export MISE_DISABLE_TOOLS=node
    ```

    Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

    > *[No terminal output.]*

    Notice the effects of:

    - `MISE_DISABLE_TOOLS=node` restores the earlier tool selection.

<a name="resume-env-6"></a>

12. Pass the recovered software and setup identities to the next shell.

    Invoke this:

    ```sh
    export CODE SOFTWARE SETUP
    ```

    Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

    > *[No terminal output.]*

<a name="resume-env-7"></a>

13. Restore the command search path.

    Invoke this:

    ```sh
    export PATH="$SETUP/bin:$SOFTWARE/.venv/bin:$PATH"
    ```

    Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

    > *[No terminal output.]*

    Notice the effects of:

    - `PATH` puts the isolated mise executable and installed Python entry points ahead of the existing path.

<a name="resume-env-8"></a>

14. Use [mise exec](https://mise.jdx.dev/cli/exec.html) to enter the pinned shell.

    Invoke this:

    ```sh
    mise exec -- bash --noprofile --norc
    ```

    Expect a new Bash prompt (interactive transition; the invocation has not exited):

    > *[A new interactive Bash session begins.]*

    Notice the effects of:

    - `--` introduces the child Bash command. Stay in that shell; repeat the [tool checks](guide-compose.md#check-tools) if needed.

<a name="optional-components"></a>

### Choose optional implementations

<a name="selection"></a>

Choose the Python packages you need. The generator and extractor selections are alternatives, not mandatory successive installations. A sync can remove unselected packages.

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
   > ...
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
   > ...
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
   > ...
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

The browser archiver is independent of these Python installations. Follow [native capture](contract-capture.md) and its distribution reference for its separate build. The core rehearsal excludes Node.

<a name="basis"></a>

## Read the evidence at its proper scope

<a name="authorities"></a>

Supporting documents distinguish `Basis: Generated` from `Basis: Authored`. Generated references state mechanically extracted native declarations and take precedence over authored examples within that scope. Version metadata identifies the component version; exact origin and byte identities are in the reference manifest. Authored guides supply purpose, prerequisites, worked context and interpretation. Native implementation and executable tests remain the authority for behavior.

<a name="custody"></a>

The reference checker verifies the owned generated set against trusted software, not merely the metadata label. Release evidence identifies the applicable accepted documentation edition.

<a name="operation"></a>

Continue with [the first work](guide-compose.md), [following a publication](guide-publish.md), [assets](guide-assets.md), [reader views](guide-read.md), [recovery](guide-preserve.md), [conversation review](guide-conversations.md) and [configuration and command recipes](contract-configuration.md).
