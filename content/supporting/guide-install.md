---
title: Install GuavaJam from its public repository
abstract: Obtain an exact reviewed source revision, install its required tools on Ubuntu, and leave a reusable working environment.
metadata:
  type: guided workflow
  component: guavajam
  basis: authored
---

<a name="metadata"></a>

<a name="start"></a>

Set up GuavaJam once, then use the same installation for writing, reading, checking or preserving a work. This workflow ends with the core command available in a dedicated *shell*, the program that reads your terminal commands. It does not create an example work.

<a name="limits"></a>

Start on Ubuntu 24.04 LTS (x86-64) with a normal user allowed to use sudo, working package repositories including Universe, and internet access. No development tools, hosting account, cloud store or signing key are assumed. Choose the exact software you intend to run using [Choose software and check its evidence](guide-software.md). If you already completed this installation, [return to your installed tools](guide-resume.md).

<a name="reading-turns"></a>

Run one numbered invocation at a time in the stated shell. Continue only when its response agrees with the example; stop on unexpected errors. *stdout* is normal command output; *stderr* is a separate output stream often used for diagnostics and progress. An *exit code* reports whether a completed command succeeded; `0` normally means success. Angle brackets replace varying values, and `...` marks omissions. Bracketed prose describes effects rather than terminal text. The linked recording supplies the shown observations; paths, commit IDs and terminal formatting have been normalized. The [generated contract elements](guide-software.md#basis) describe the command declarations.

<a name="setup"></a>

## 1. Begin in Ubuntu

<a name="open-shell"></a>

1. Open your Terminal application. Use [Bash](https://www.gnu.org/software/bash/manual/html_node/Invoking-Bash.html) for the installation.

   Invoke this:

   ```sh
   bash --noprofile --norc
   ```

   Expect a new Bash prompt (interactive transition; the invocation has not exited):

   > *[A new interactive Bash session begins.]*

   Notice the effects of:

   - `--noprofile --norc` avoids Bash's usual startup files.

<a name="preflight-1"></a>

2. Read the [operating-system identification file](https://www.freedesktop.org/software/systemd/man/latest/os-release.html) with [cat](https://www.gnu.org/software/coreutils/manual/html_node/cat-invocation.html).

   Invoke this:

   ```sh
   cat /etc/os-release
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > PRETTY_NAME="Ubuntu 24.04.5 LTS"
   > ...
   > VERSION_ID="24.04"
   > ...
   > ```

   Notice the effects of:

   - `/etc/os-release` identifies the installed distribution. Continue only on Ubuntu 24.04.

<a name="preflight-2"></a>

3. Use [uname](https://www.gnu.org/software/coreutils/manual/html_node/uname-invocation.html) to identify the architecture.

   Invoke this:

   ```sh
   uname -m
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > x86_64
   > ```

   Notice the effects of:

   - `-m` prints the machine type. This guide requires x86-64 (reported as `x86_64`).

<a name="system-changes"></a>

APT, Ubuntu’s package manager, changes the system. The selected tools have their own setup directory. Already installed packages may report no changes. The recorded run used a temporary Ubuntu system and reported an apt-utils warning during fresh package installation.

<a name="apt-update"></a>

4. Refresh Ubuntu's package indexes with [apt-get](https://manpages.ubuntu.com/manpages/noble/en/man8/apt-get.8.html). [sudo](https://www.sudo.ws/docs/man/sudo.man/) requests administrator permission; enter your password if prompted.

   Invoke this:

   ```sh
   sudo apt-get update
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > ...
   > Reading package lists...
   > ```

   Notice the effects of:

   - `update` refreshes package information, not installed packages.

<a name="certificates"></a>

### Prepare HTTPS access

<a name="ca-install"></a>

1. Install the certificate bundle needed to verify HTTPS servers.

   Invoke this:

   ```sh
   sudo apt-get install --yes --no-install-recommends ca-certificates
   ```

   Expect exit code `0` with stdout like this (stderr follows) ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > ...
   > Setting up ca-certificates (20261130ubuntu0.24.04.1) ...
   > ...
   > ```

   And stderr like this:

   > ```text
   > debconf: delaying package configuration, since apt-utils is not installed
   > ```

   Notice the effects of:

   - `install` installs the named package.
   - `--yes` accepts installation; omit it to review before agreeing.
   - `--no-install-recommends` omits recommended but non-required packages.
   - `ca-certificates` supplies trusted root certificates.

<a name="git-tool"></a>

### Obtain Git

<a name="git-install"></a>

1. Install Git to obtain source and record editions.

   Invoke this:

   ```sh
   sudo apt-get install --yes --no-install-recommends git
   ```

   Expect exit code `0` with stdout like this (stderr follows) ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > ...
   > Setting up git (1:2.43.0-1ubuntu7.5) ...
   > ...
   > ```

   And stderr like this:

   > ```text
   > debconf: delaying package configuration, since apt-utils is not installed
   > ```

   Notice the effects of:

   - `git` selects Ubuntu's Git package.

<a name="git-check"></a>

2. Check [Git](https://git-scm.com/docs/git) before using it.

   Invoke this:

   ```sh
   git --version
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > git version 2.43.0
   > ```

   Notice the effects of:

   - `--version` reports the installed version. SSH signing requires Git 2.34 or later.

<a name="selected"></a>

## 2. Obtain the reviewed software

<a name="choose-code"></a>

1. After [choosing the software and checking its evidence](guide-software.md), enter its exact 40-character *commit ID*, the identifier for that saved Git revision. For a prepared distribution, use `software.revision` from its retained evidence. To examine the source behind this documentation, use `origin.revision` from the [reference manifest](https://github.com/nashspence/guavajam/blob/530222981b600c7a7894acc335b8e75ddc4d2cfa/content/guavajam-reference.json), after reviewing that source and how you obtained it. Bash [read](https://www.gnu.org/software/bash/manual/html_node/Bash-Builtins.html) collects the value.

   Invoke this:

   ```sh
   read -r -p 'Exact reviewed software commit SHA: ' CODE
   ```

   Expect this interactive prompt, then exit code `0` after entering your value ([recorded status](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[Prompt: Exact reviewed software commit SHA: Enter the requested value.]*

   Notice the effects of:

   - `-r` preserves backslashes; `-p` introduces the prompt.
   - `CODE` stores the selected commit, not a tree or documentation identity.

<a name="setup-directory-1"></a>

2. Use [umask](https://www.gnu.org/software/bash/manual/html_node/Bourne-Shell-Builtins.html) to keep newly created setup files private.

   Invoke this:

   ```sh
   umask 077
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - `077` excludes group and other-user permissions.

<a name="setup-directory-2"></a>

3. Use [mktemp](https://www.gnu.org/software/coreutils/manual/html_node/mktemp-invocation.html) to create a separate setup directory.

   Invoke this:

   ```sh
   SETUP=$(mktemp -d "$HOME/guavajam-setup.XXXXXX")
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - `-d` creates a directory; the six X characters are replaced with a random suffix.
   - `SETUP=$(...)` saves the path returned by [command substitution](https://www.gnu.org/software/bash/manual/html_node/Command-Substitution.html); `$HOME` is your home directory.

<a name="setup-directory-3"></a>

4. Display the setup directory with [printf](https://www.gnu.org/software/bash/manual/html_node/Bash-Builtins.html#index-printf). Keep the path to return later.

   Invoke this:

   ```sh
   printf '%s\n' "$SETUP"
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > <SETUP>
   > ```

   Notice the effects of:

   - `'%s\n'` prints one string and a newline; `"$SETUP"` expands the saved path as one argument.

<a name="clone-code-1"></a>

5. Choose a new path for the software checkout.

   Invoke this:

   ```sh
   SOFTWARE="$SETUP/guavajam"
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - `SOFTWARE` names a directory inside `SETUP`; the assignment creates no directory.

<a name="clone-code-2"></a>

6. Use [git clone](https://git-scm.com/docs/git-clone) to copy the public software repository. A *repository* holds files and their saved Git history; a *clone* is a local copy of it.

   Invoke this:

   ```sh
   git clone https://github.com/nashspence/guavajam.git "$SOFTWARE"
   ```

   Expect exit code `0` with stderr like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > Cloning into '<SOFTWARE>'...
   > ```

   Notice the effects of:

   - The first operand is the repository URL; the second is the new checkout destination.

<a name="checkout-code-1"></a>

7. Use [cd](https://www.gnu.org/software/bash/manual/html_node/Bourne-Shell-Builtins.html) to enter the new checkout.

   Invoke this:

   ```sh
   cd "$SOFTWARE"
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - `"$SOFTWARE"` becomes the current working directory.

<a name="checkout-code-2"></a>

8. Use [git checkout](https://git-scm.com/docs/git-checkout) to select the reviewed source.

   Invoke this:

   ```sh
   git checkout --detach "$CODE"
   ```

   Expect exit code `0` with stderr like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > HEAD is now at <software short SHA> Qualify numbered passages against ordinary native list controls in reader engines
   > ```

   Notice the effects of:

   - `--detach` selects a commit rather than a moving branch.
   - `"$CODE"` is the exact commit selected above.

<a name="check-code"></a>

9. Use [git rev-parse](https://git-scm.com/docs/git-rev-parse) to confirm the checked-out identity. Review the selected source and configuration before running its tools.

   Invoke this:

   ```sh
   git rev-parse HEAD
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > <CODE>
   > ```

   Notice the effects of:

   - `HEAD` identifies the selected commit; the printed SHA must equal `CODE`. Stop if it differs.

<a name="toolchain"></a>

## 3. Install the required tools

<a name="read-pins"></a>

1. Inspect the tool configuration. Its *pins* select exact tool versions. Python runs the core, uv installs Python packages, and Pandoc reads the structure of Markdown, the text format used for the work. Node is not needed for this installation.

   Invoke this:

   ```sh
   cat mise.toml
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > [tools]
   > python = "3.12.12"
   > uv = "0.11.24"
   > node = "24.10.0"
   > pandoc = "3.12.1"
   > ```

   Notice the effects of:

   - `mise.toml` records the pinned versions.

<a name="mise-tool"></a>

### Obtain mise

<a name="curl-install"></a>

1. Install curl to retrieve release files over HTTPS.

   Invoke this:

   ```sh
   sudo apt-get install --yes --no-install-recommends curl
   ```

   Expect exit code `0` with stdout like this (stderr follows) ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > ...
   > Setting up curl (8.5.0-2ubuntu10.16) ...
   > ...
   > ```

   And stderr like this:

   > ```text
   > debconf: delaying package configuration, since apt-utils is not installed
   > ```

   Notice the effects of:

   - `curl` selects the downloader package.

<a name="curl-check"></a>

2. Check [curl](https://curl.se/docs/manpage.html) before downloading the mise release.

   Invoke this:

   ```sh
   curl --version
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > curl 8.5.0 (x86_64-pc-linux-gnu) libcurl/8.5.0 OpenSSL/3.0.13 zlib/1.3 brotli/1.1.0 zstd/1.5.5 libidn2/2.3.7 libpsl/0.21.2 (+libidn2/2.3.7) libssh/0.10.6/openssl/zlib nghttp2/1.59.0 librtmp/2.3 OpenLDAP/2.6.10
   > ...
   > ```

<a name="minisign-install"></a>

3. Install minisign to verify the release checksum list’s signature. A *checksum* is calculated from a file’s bytes. A *digital signature* lets you check that the list was signed by a particular key and has not changed since signing.

   Invoke this:

   ```sh
   sudo apt-get install --yes --no-install-recommends minisign
   ```

   Expect exit code `0` with stdout like this (stderr follows) ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > ...
   > Setting up minisign (0.11-1) ...
   > ...
   > ```

   And stderr like this:

   > ```text
   > debconf: delaying package configuration, since apt-utils is not installed
   > ```

   Notice the effects of:

   - `minisign` selects the signature-verification package.

<a name="minisign-check"></a>

4. Check [minisign](https://jedisct1.github.io/minisign/) before verifying the release.

   Invoke this:

   ```sh
   minisign -v
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > minisign 0.11
   > ```

   Notice the effects of:

   - `-v` displays its version.

<a name="mise-purpose"></a>

mise manages the selected tool versions. Check the [mise release](https://mise.jdx.dev/installing-mise.html) before running it. This guide uses a particular reviewed version, so its instructions and observations refer to the same download.

<a name="mise-location-1"></a>

5. We will install a [specific mise release](https://github.com/jdx/mise/releases/tag/v2026.11.0) to select the configured versions. Use [mkdir](https://www.gnu.org/software/coreutils/manual/html_node/mkdir-invocation.html) to separate downloads from executables.

   Invoke this:

   ```sh
   mkdir "$SETUP/download" "$SETUP/bin"
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - The two operands are new directories inside the rehearsal's setup.

<a name="mise-location-2"></a>

6. Enter the download directory.

   Invoke this:

   ```sh
   cd "$SETUP/download"
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

<a name="mise-location-3"></a>

7. Save the reviewed mise release URL.

   Invoke this:

   ```sh
   MISE_RELEASE=https://github.com/jdx/mise/releases/download/v2026.11.0
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - `MISE_RELEASE` selects version 2026.11.0; no network request has been made.

<a name="mise-location-4"></a>

8. Select the Linux x86-64 binary's filename.

   Invoke this:

   ```sh
   MISE_ASSET=mise-v2026.11.0-linux-x64
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - `MISE_ASSET` identifies the asset for the architecture checked earlier.

<a name="mise-download-1"></a>

9. Download the release executable. Do not run it yet.

   Invoke this:

   ```sh
   curl --fail --location --remote-name "$MISE_RELEASE/$MISE_ASSET"
   ```

   Expect exit code `0` with stderr like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > ...
   > 100  167M  100  167M    0     0   244M      0 --:--:-- --:--:-- --:--:--  244M
   > ```

   Notice the effects of:

   - `--fail` rejects HTTP errors; `--location` follows redirects.
   - `--remote-name` saves the original filename; the URL combines the release and asset.

<a name="mise-download-2"></a>

10. Download the checksum list for that release.

    Invoke this:

    ```sh
    curl --fail --location --remote-name "$MISE_RELEASE/SHASUMS256.txt"
    ```

    Expect exit code `0` with stderr like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

    > ```text
    > ...
    > 100  3688  100  3688    0     0  90135      0 --:--:-- --:--:-- --:--:-- 90135
    > ```

    Notice the effects of:

    - `SHASUMS256.txt` declares file hashes.

<a name="mise-download-3"></a>

11. Download the checksum list's detached signature.

    Invoke this:

    ```sh
    curl --fail --location --remote-name "$MISE_RELEASE/SHASUMS256.txt.minisig"
    ```

    Expect exit code `0` with stderr like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

    > ```text
    > ...
    > 100   309  100   309    0     0   8206      0 --:--:-- --:--:-- --:--:--  8206
    > ```

    Notice the effects of:

    - `SHASUMS256.txt.minisig` is the signature, not the trusted key.

<a name="mise-signature"></a>

12. Verify the checksum list using the public key independently published in mise's [manual installation instructions](https://mise.jdx.dev/installing-mise.html#manual-download).

    Invoke this:

    ```sh
    minisign -Vm SHASUMS256.txt \
      -P RWTC3g8W3z4RZK3V3qv7fa1QY4JEWyBtqIHW+85QlJpZc5yG+uNYNBSZ
    ```

    Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

    > ```text
    > Signature and comment signature verified
    > ...
    > ```

    Notice the effects of:

    - `-V` verifies; `-m SHASUMS256.txt` identifies the signed file.
    - `-P` supplies the independently selected public key. Stop unless verification succeeds.

<a name="mise-checksum"></a>

13. Use [sha256sum](https://www.gnu.org/software/coreutils/manual/html_node/sha2-utilities.html) to verify the binary against the signed list.

    Invoke this:

    ```sh
    sha256sum --check --ignore-missing SHASUMS256.txt
    ```

    Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

    > ```text
    > ./mise-v2026.11.0-linux-x64: OK
    > ```

    Notice the effects of:

    - `--check` checks listed hashes; `--ignore-missing` skips release assets not downloaded.
    - The selected executable must report OK.

<a name="mise-install-1"></a>

14. Only after both checks succeed, use [install](https://www.gnu.org/software/coreutils/manual/html_node/install-invocation.html) to copy the verified binary.

    Invoke this:

    ```sh
    install -m 0755 "$MISE_ASSET" "$SETUP/bin/mise"
    ```

    Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

    > *[No terminal output.]*

    Notice the effects of:

    - `-m 0755` gives the copy executable permissions.
    - The operands select the downloaded asset and its new path as `mise`.

<a name="mise-install-2"></a>

15. Use Bash [export](https://www.gnu.org/software/bash/manual/html_node/Bourne-Shell-Builtins.html) to put the private bin directory first on the command search path.

    Invoke this:

    ```sh
    export PATH="$SETUP/bin:$PATH"
    ```

    Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

    > *[No terminal output.]*

    Notice the effects of:

    - `PATH="$SETUP/bin:$PATH"` prepends the directory; child processes inherit the new value.

<a name="mise-version-1"></a>

16. Use Bash [command](https://www.gnu.org/software/bash/manual/html_node/Bash-Builtins.html) to check the executable selected by the shell.

    Invoke this:

    ```sh
    command -v mise
    ```

    Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

    > ```text
    > <SETUP>/bin/mise
    > ```

    Notice the effects of:

    - `-v` reports the command location rather than executing it. It must be inside `SETUP/bin`.

<a name="mise-version-2"></a>

17. Check the [mise](https://mise.jdx.dev/cli/) version. Keep this selected version while following the workflow.

    Invoke this:

    ```sh
    mise --version
    ```

    Expect exit code `0` with stdout like this (stderr follows) ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

    > ```text
    > 2026.11.0 linux-x64 (2026-11-03)
    > ```

    And stderr like this:

    > ```text
    > mise WARN  mise version 2026.12.1 available
    > mise WARN  To update, run mise self-update
    > ```

<a name="mise-state-1"></a>

18. Keep the selected tools in this setup’s own [mise directories](https://mise.jdx.dev/directories.html).

    Invoke this:

    ```sh
    export MISE_DATA_DIR="$SETUP/mise/data"
    ```

    Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

    > *[No terminal output.]*

    Notice the effects of:

    - `MISE_DATA_DIR` is where mise installs tools.

<a name="mise-state-2"></a>

19. Isolate the configuration directory.

    Invoke this:

    ```sh
    export MISE_CONFIG_DIR="$SETUP/mise/config"
    ```

    Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

    > *[No terminal output.]*

    Notice the effects of:

    - `MISE_CONFIG_DIR` selects the local configuration.

<a name="mise-state-3"></a>

20. Isolate the cache.

    Invoke this:

    ```sh
    export MISE_CACHE_DIR="$SETUP/mise/cache"
    ```

    Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

    > *[No terminal output.]*

    Notice the effects of:

    - `MISE_CACHE_DIR` selects cached downloads and related data.

<a name="mise-state-4"></a>

21. Isolate local state.

    Invoke this:

    ```sh
    export MISE_STATE_DIR="$SETUP/mise/state"
    ```

    Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

    > *[No terminal output.]*

    Notice the effects of:

    - `MISE_STATE_DIR` selects state, including trust decisions. These exports do not edit shell startup files.

<a name="trust-config-1"></a>

22. Return to the reviewed software checkout.

    Invoke this:

    ```sh
    cd "$SOFTWARE"
    ```

    Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

    > *[No terminal output.]*

<a name="trust-config-2"></a>

23. Use [mise trust](https://mise.jdx.dev/cli/trust.html) after reviewing the configuration.

    Invoke this:

    ```sh
    mise trust
    ```

    Expect exit code `0` with stderr like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

    > ```text
    > mise trusted <SETUP>/guavajam
    > ```

    Notice the effects of:

    - Trust authorizes mise to use the checkout's configuration; it does not edit `mise.toml`.

<a name="trust-config-3"></a>

24. Exclude Node from this core-only exercise.

    Invoke this:

    ```sh
    export MISE_DISABLE_TOOLS=node
    ```

    Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

    > *[No terminal output.]*

    Notice the effects of:

    - `MISE_DISABLE_TOOLS=node` disables that tool for this shell and its children.

<a name="python"></a>

### Install Python

<a name="python-install"></a>

1. Install Python, the language the core runs in, with [mise install](https://mise.jdx.dev/cli/install.html).

   Invoke this:

   ```sh
   mise install python
   ```

   Expect exit code `0` with stderr like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > ...
   > mise ✓ python@3.12.12  1.3s  cpython-3.12.12+20260211-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz
   > ...
   > ```

   Notice the effects of:

   - The bare tool name `python` selects the version in the reviewed configuration.

<a name="python-where"></a>

2. Locate Python with [mise where](https://mise.jdx.dev/cli/where.html).

   Invoke this:

   ```sh
   mise where python
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > <SETUP>/mise/data/installs/python/3.12.12
   > ```

   Notice the effects of:

   - The `python` operand selects the configured tool's installation directory.

<a name="uv"></a>

### Install uv

<a name="uv-install"></a>

1. Install uv, the Python package installer.

   Invoke this:

   ```sh
   mise install uv
   ```

   Expect exit code `0` with stderr like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > ...
   > mise ✓ uv@0.11.24  806ms  uv-x86_64-unknown-linux-gnu.tar.gz
   > ...
   > ```

   Notice the effects of:

   - `uv` selects the pinned installer.

<a name="uv-where"></a>

2. Locate the installed uv.

   Invoke this:

   ```sh
   mise where uv
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > <SETUP>/mise/data/installs/uv/0.11.24
   > ```

<a name="pandoc"></a>

### Install Pandoc

<a name="pandoc-install"></a>

1. Install Pandoc, which parses the work's Markdown.

   Invoke this:

   ```sh
   mise install pandoc
   ```

   Expect exit code `0` with stderr like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > ...
   > mise ✓ pandoc@3.12.1  1.1s  pandoc-3.12.1-linux-amd64.tar.gz
   > ...
   > ```

   Notice the effects of:

   - `pandoc` selects the pinned parser.

<a name="pandoc-where"></a>

2. Locate the installed Pandoc.

   Invoke this:

   ```sh
   mise where pandoc
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > <SETUP>/mise/data/installs/pandoc/3.12.1
   > ```

<a name="package"></a>

### Install GuavaJam

<a name="install"></a>

1. Install the core package from this checkout with [mise exec](https://mise.jdx.dev/cli/exec.html) and [uv sync](https://docs.astral.sh/uv/reference/cli/#uv-sync). uv creates a *virtual environment*, a directory that keeps this installation’s Python packages together.

   Invoke this:

   ```sh
   mise exec -- uv sync --locked --package guavajam --no-dev
   ```

   Expect exit code `0` with stderr like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > Using CPython 3.12.12 interpreter at: <SETUP>/mise/data/installs/python/3.12.12/bin/python3
   > Creating virtual environment at: .venv
   > ...
   >  + guavajam==0.1.0 (from file://<SOFTWARE>)
   > ...
   > ```

   Notice the effects of:

   - `--` separates mise's options from the child command.
   - `--locked` rejects a required lockfile change.
   - `--package guavajam` selects the core workspace package; `--no-dev` omits development dependencies.

<a name="ssh-tool"></a>

### OpenSSH

<a name="ssh-install"></a>

1. Install OpenSSH before creating a signing key. This is the final system-package installation.

   Invoke this:

   ```sh
   sudo apt-get install --yes --no-install-recommends openssh-client
   ```

   Expect exit code `0` with stdout like this (stderr follows) ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > ...
   > Setting up openssh-client (1:9.6p1-3ubuntu13.20) ...
   > ...
   > ```

   And stderr like this:

   > ```text
   > debconf: delaying package configuration, since apt-utils is not installed
   > ```

   Notice the effects of:

   - `openssh-client` provides `ssh-keygen` for signing and verification.

<a name="ssh-check"></a>

2. Confirm that the signing utility is available.

   Invoke this:

   ```sh
   command -v ssh-keygen
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > /usr/bin/ssh-keygen
   > ```

<a name="enter-tools"></a>

### Enter the tool environment

<a name="environment-1"></a>

1. Make the selected source paths available to the next shell.

   Invoke this:

   ```sh
   export CODE SOFTWARE SETUP
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - `export CODE SOFTWARE SETUP` passes the existing values to child processes.

<a name="environment-2"></a>

2. Put the installed GuavaJam entry point on the shell's command path.

   Invoke this:

   ```sh
   export PATH="$SOFTWARE/.venv/bin:$PATH"
   ```

   Expect exit code `0` with no stdout or stderr ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > *[No terminal output.]*

   Notice the effects of:

   - `.venv/bin` contains commands installed by uv.

<a name="environment-3"></a>

3. Enter the dedicated shell with the selected tools; stay in it for the rest of the guide.

   Invoke this:

   ```sh
   mise exec -- bash --noprofile --norc
   ```

   Expect a new Bash prompt (interactive transition; the invocation has not exited):

   > *[A new interactive Bash session begins.]*

   Notice the effects of:

   - `mise exec --` starts Bash with the configured environment.

<a name="check-tools"></a>

### Confirm the selected tools

<a name="check-guavajam-1"></a>

1. Check the selected [Python](https://docs.python.org/3/using/cmdline.html) runtime.

   Invoke this:

   ```sh
   python --version
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > Python 3.12.12
   > ```

<a name="check-guavajam-2"></a>

2. Check the selected [uv](https://docs.astral.sh/uv/reference/cli/) executable.

   Invoke this:

   ```sh
   uv --version
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > uv 0.11.24 (x86_64-unknown-linux-gnu)
   > ```

<a name="check-guavajam-3"></a>

3. Check the selected [Pandoc](https://pandoc.org/MANUAL.html) parser.

   Invoke this:

   ```sh
   pandoc --version
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > pandoc 3.12.1
   > ...
   > ```

<a name="check-guavajam-4"></a>

4. Locate the installed GuavaJam command.

   Invoke this:

   ```sh
   command -v guavajam
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > <SOFTWARE>/.venv/bin/guavajam
   > ```

   Notice the effects of:

   - The path must be in the reviewed checkout's virtual environment.

<a name="check-guavajam-5"></a>

5. Read GuavaJam's command list. [Distribution declarations](reference-distributions.md#versions) identify the installed implementations.

   Invoke this:

   ```sh
   guavajam --help
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > usage: guavajam COMMAND [arguments]
   > ...
   > ```

   Notice the effects of:

   - `--help` prints the entry point's supported commands rather than changing a work.

<a name="scope"></a>

Confirm that each selected version matches the configuration and that the GuavaJam command belongs to the reviewed checkout. You now have the core tools in a dedicated shell, ready for another workflow. Keep the absolute `SETUP` path and exact `CODE` value; they identify this installation.

<a name="finish"></a>

## Keep the installation for later

<a name="retained-setup"></a>

Keep the setup directory while you use these tools. When finished, leave the tool shell and then the setup shell by entering `exit` once in each. [Return to your installed tools](guide-resume.md) explains how to reopen the same environment in a new terminal. Removing the setup directory removes its local tools and checkout; Ubuntu packages installed through APT remain installed.

<a name="continue"></a>

You can now [create your first work](guide-compose.md), [follow a publication](guide-publish.md), or [add an optional tool](guide-tools.md). Other workflows state any additional inputs they need. The [configuration contract](contract-configuration.md) describes the settings and command wrappers.
