---
title: Session setup
abstract: "A new shell using the retained installation."
metadata:
  type: workflow
  component: guavajam
  basis: authored
  os: ubuntu 24.04
  architecture: x86-64
  shell: bash
---

<a name="metadata"></a>

<a name="start"></a>

I used a coding agent to reopen the installation recorded in [Installation](guide-install.md). The setup directory and selected software commit ID were retained. Checking the commit ID alone did not establish that local files remained unchanged.

<a name="goal"></a>

The session restored the dedicated *shell*, the program that reads terminal commands, and its installed tools. It did not restore another workflow's work paths, signing policy or catalog.

<a name="reading-turns"></a>

The numbered invocations and responses are from the linked recording. *stdout* is normal command output; *stderr* carries diagnostics and progress. An *exit code* reports the outcome of a completed command; `0` normally means success. Angle brackets replace varying values, `...` marks omissions, and bracketed prose describes effects rather than terminal text. The retained record normalizes paths, commit IDs and terminal formatting.

<a name="resume"></a>

## New shell

<a name="resume-shell"></a>

1. I began a fresh [Bash](https://www.gnu.org/software/bash/manual/html_node/Invoking-Bash.html) session.

   ```sh
   bash --noprofile --norc
   ```

   Observed a new Bash prompt (interactive transition; the invocation has not exited):

   > *[A new interactive Bash session begins.]*

   Notes:

   - `--noprofile --norc` avoids startup files.

<a name="resume-input-1"></a>

2. I supplied the absolute path of the retained setup with [read](https://www.gnu.org/software/bash/manual/html_node/Bash-Builtins.html).

   ```sh
   read -r -p 'Existing setup directory (absolute path): ' SETUP
   ```

   Observed this interactive prompt, then exit code `0` after the selected value was entered ([recorded status](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[Prompt: Existing setup directory (absolute path): The selected value was entered.]*

   Notes:

   - `-r` preserves backslashes; `-p` shows the prompt; `SETUP` stores the path.

<a name="resume-input-2"></a>

3. I supplied the retained software commit ID, also called its SHA.

   ```sh
   read -r -p 'Exact reviewed software commit SHA: ' CODE
   ```

   Observed this interactive prompt, then exit code `0` after the selected value was entered ([recorded status](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[Prompt: Exact reviewed software commit SHA: The selected value was entered.]*

   Notes:

   - `CODE` stores the full SHA.

<a name="resume-input-3"></a>

4. I recovered the checkout path.

   ```sh
   SOFTWARE="$SETUP/guavajam"
   ```

   Observed exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notes:

   - `SOFTWARE` expands to the checkout inside `SETUP`.

<a name="resume-input-4"></a>

5. I used [cd](https://www.gnu.org/software/bash/manual/html_node/Bourne-Shell-Builtins.html) to enter the retained checkout.

   ```sh
   cd "$SOFTWARE"
   ```

   Observed exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

<a name="resume-input-5"></a>

6. I used [git rev-parse](https://git-scm.com/docs/git-rev-parse) to check the selected commit ID before using the retained installation.

   ```sh
   git rev-parse HEAD
   ```

   Observed exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > <CODE>
   > ```

   Notes:

   - `HEAD` matched `CODE`.

<a name="resume-env-1"></a>

7. I restored the isolated [mise directories](https://mise.jdx.dev/directories.html) with Bash [export](https://www.gnu.org/software/bash/manual/html_node/Bourne-Shell-Builtins.html).

   ```sh
   export MISE_DATA_DIR="$SETUP/mise/data"
   ```

   Observed exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notes:

   - `MISE_DATA_DIR` identifies installed tools.

<a name="resume-env-2"></a>

8. I restored the configuration path.

   ```sh
   export MISE_CONFIG_DIR="$SETUP/mise/config"
   ```

   Observed exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notes:

   - `MISE_CONFIG_DIR` selects retained configuration.

<a name="resume-env-3"></a>

9. I restored the cache path.

   ```sh
   export MISE_CACHE_DIR="$SETUP/mise/cache"
   ```

   Observed exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notes:

   - `MISE_CACHE_DIR` selects the retained cache.

<a name="resume-env-4"></a>

10. I restored the trust and state path.

    ```sh
    export MISE_STATE_DIR="$SETUP/mise/state"
    ```

    Observed exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

    > *[No terminal output.]*

    Notes:

    - `MISE_STATE_DIR` selects local state.

<a name="resume-env-5"></a>

11. I kept Node excluded for the core Python tools.

    ```sh
    export MISE_DISABLE_TOOLS=node
    ```

    Observed exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

    > *[No terminal output.]*

    Notes:

    - `MISE_DISABLE_TOOLS=node` restores the earlier tool selection.

<a name="resume-env-6"></a>

12. I passed the recovered software and setup identities to the next shell.

    ```sh
    export CODE SOFTWARE SETUP
    ```

    Observed exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

    > *[No terminal output.]*

<a name="resume-env-7"></a>

13. I restored the command search path.

    ```sh
    export PATH="$SETUP/bin:$SOFTWARE/.venv/bin:$PATH"
    ```

    Observed exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

    > *[No terminal output.]*

    Notes:

    - `PATH` puts the isolated mise executable and installed Python entry points ahead of the existing path.

<a name="resume-env-8"></a>

14. I used [mise exec](https://mise.jdx.dev/cli/exec.html) to enter the pinned shell.

    ```sh
    mise exec -- bash --noprofile --norc
    ```

    Observed a new Bash prompt (interactive transition; the invocation has not exited):

    > *[A new interactive Bash session begins.]*

    Notes:

    - `--` introduces the child Bash command. The [tool checks](guide-install.md#check-tools) record the versions and executable path.

<a name="ready"></a>

## Restored environment

<a name="result"></a>

`SETUP` named the retained installation, `SOFTWARE` its checkout and `CODE` its selected revision. The recorded session entered the pinned shell. No publication or example directory was opened or changed.

<a name="continue"></a>

Related workflows: [Example publication](guide-compose.md), [Checking a publication](guide-publish.md), [Optional tools](guide-tools.md), [Publishing with external files](guide-assets.md) and [Archiving and recovery](guide-preserve.md). The [configuration specification](contract-configuration.md) describes the settings.
