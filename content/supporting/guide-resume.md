---
title: Session setup
abstract: Reopen a retained GuavaJam installation in a new terminal and check which tools you are about to use.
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

Use this workflow when you have closed the terminal after [installing GuavaJam](guide-install.md). You need the retained setup directory's absolute path and the exact software commit ID you selected. This path assumes the source and installed files have remained unchanged since review. Checking the commit ID does not detect local edits. If you changed or removed the installation, review those changes or begin with a new installation before continuing.

<a name="goal"></a>

You will finish inside a dedicated *shell*, the program that reads your terminal commands, using the same installed tools. This restores the tool environment. A different workflow’s work paths, signing policy, catalog and other inputs must be supplied again when that workflow asks for them.

<a name="reading-turns"></a>

Run the numbered invocations in order. `0` is a successful *exit code*, the outcome reported by a completed command. *stdout* and *stderr* are its normal and diagnostic output streams. Angle brackets replace varying values. Bracketed prose describes an interactive effect or silence, not terminal text. The linked run records the displayed observations. Stop if a command fails or the software identity differs from your retained value.

<a name="resume"></a>

## Reopen the installation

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

3. Supply the exact reviewed software commit ID from your retained evidence. This is the full identifier also called its SHA.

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

6. Use [git rev-parse](https://git-scm.com/docs/git-rev-parse) to check the selected commit ID before using the retained installation.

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

    - `--` introduces the child Bash command. Stay in that shell and repeat the [tool checks](guide-install.md#check-tools). Check the displayed versions and executable path before continuing.

<a name="ready"></a>

## Continue in the checked environment

<a name="result"></a>

After the linked tool checks agree, keep this shell open for the workflow you chose. `SETUP` names the retained installation, `SOFTWARE` names its checkout, and `CODE` identifies its selected revision. No publication or example directory has been opened or changed by these steps.

<a name="continue"></a>

Continue with [your first work](guide-compose.md), [following a publication](guide-publish.md), [adding an optional tool](guide-tools.md), [external assets](guide-assets.md), or [preserving an edition](guide-preserve.md). When finished, enter `exit` in the tool shell and once more in the setup shell. See the [configuration contract](contract-configuration.md) for the settings these commands use.
