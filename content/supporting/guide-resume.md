---
title: Session setup
abstract: "A new shell using the retained installation."
metadata:
  type: workflow
  component: guavajam
  basis: authored
  architecture: "x86-64"
  os: "ubuntu 24.04"
  shell: "dash"
---

<a name="metadata"></a>

<a name="workflow-introduction"></a>

## Introduction

<a name="start"></a>

I used a coding agent to reopen the installation recorded in [Installation](guide-install.md) and restore the tool environment in a new shell. [Configuration and command recipes](contract-configuration.md) identifies the settings and wrappers used with that environment.

<a name="resume"></a>

## New shell

<a name="resume-shell"></a>

The installation fixture launched a separate noninteractive `/bin/sh` script after the installation script completed, with no retained tool paths in its initial environment. This was recorder setup rather than an observed interactive prompt.

<a name="resume-input-1"></a>

1. I supplied the retained absolute setup path from the recorder’s input file, after writing the prompt to stderr.

   ```sh
   printf '%s' 'Existing setup directory (absolute path): ' >&2
   IFS= read -r SETUP
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard error excerpt:

   > ```text
   > Existing setup directory (absolute path):
   > ```

   Notes:

   - `printf` writes the prompt to stderr; `IFS= read -r SETUP` reads the supplied absolute path unchanged.

<a name="resume-input-2"></a>

2. I supplied the same full reviewed software commit ID from the recorder’s input file.

   ```sh
   printf '%s' 'Exact reviewed software commit SHA: ' >&2
   IFS= read -r CODE
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard error excerpt:

   > ```text
   > Exact reviewed software commit SHA:
   > ```

   Notes:

   - `CODE` receives the same full SHA used for installation, rather than a moving branch name.

<a name="resume-input-3"></a>

3. I recovered the checkout path.

   ```sh
   SOFTWARE="$SETUP/guavajam"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `SOFTWARE` expands to the checkout inside `SETUP`.

<a name="resume-input-4"></a>

4. I used [cd](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html) to enter the retained checkout.

   ```sh
   cd "$SOFTWARE"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   > *[No stdout or stderr.]*

<a name="resume-input-5"></a>

5. I used [git rev-parse](https://git-scm.com/docs/git-rev-parse) to check the selected commit ID before using the retained installation.

   ```sh
   git rev-parse HEAD
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard output excerpt:

   > ```text
   > <CODE>
   > ```

   Notes:

   - `HEAD` matched `CODE`.

<a name="resume-env-1"></a>

6. I restored the isolated [mise directories](https://mise.jdx.dev/directories.html) with shell [export](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html).

   ```sh
   export MISE_DATA_DIR="$SETUP/mise/data"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `MISE_DATA_DIR` identifies installed tools.

<a name="resume-env-2"></a>

7. I restored the configuration path.

   ```sh
   export MISE_CONFIG_DIR="$SETUP/mise/config"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `MISE_CONFIG_DIR` selects retained configuration.

<a name="resume-env-3"></a>

8. I restored the cache path.

   ```sh
   export MISE_CACHE_DIR="$SETUP/mise/cache"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `MISE_CACHE_DIR` selects the retained cache.

<a name="resume-env-4"></a>

9. I restored the trust and state path.

   ```sh
   export MISE_STATE_DIR="$SETUP/mise/state"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `MISE_STATE_DIR` selects local state.

<a name="resume-env-5"></a>

10. I kept Node excluded for the core Python tools.

    ```sh
    export MISE_DISABLE_TOOLS=node
    ```

    Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

    > *[No stdout or stderr.]*

    Notes:

    - `MISE_DISABLE_TOOLS=node` restores the earlier tool selection.

<a name="resume-env-6"></a>

11. I passed the recovered software and setup identities to the next shell.

    ```sh
    export CODE SOFTWARE SETUP
    ```

    Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

    > *[No stdout or stderr.]*

<a name="resume-env-7"></a>

12. I restored the command search path.

    ```sh
    export PATH="$SETUP/bin:$SOFTWARE/.venv/bin:$PATH"
    ```

    Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

    > *[No stdout or stderr.]*

    Notes:

    - `PATH` puts the isolated mise executable and installed Python entry points ahead of the existing path.

<a name="resume-env-8"></a>

13. I ran the recorder-created optional-tool script through mise and waited for it to complete.

    ```sh
    mise exec -- /bin/sh /record/optional/session.sh
    ```

    Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

    > *[No stdout or stderr.]*

    Notes:

    - `--` introduces the prepared system-sh script. The optional-tool commands execute in that script; no interactive prompt was observed.

<a name="ready"></a>

## Conclusion

<a name="result"></a>

I restored the original `SETUP`, `SOFTWARE` and `CODE` values and command path, then ran the optional-tool script through mise. The session restored the installation, not the work-specific paths or signing policy of another exercise.
