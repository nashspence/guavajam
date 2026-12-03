---
title: Your first work
abstract: Publish a field note locally, read it independently, then verify that a correction preserves the accepted history.
metadata:
  Component: guavajam
  Basis: Authored
---

<a name="metadata"></a>

<a name="start"></a>

Write a field note. Give a reader a copy. Correct the note and see what the reader can still verify.

<a name="goal"></a>

- Two signed editions.
- A citation to the first observation.
- A retained catalog that rejects older history.

<a name="limits"></a>

Start on Ubuntu 24.04 LTS (x86-64) with a normal user allowed to use sudo, working package repositories including Universe, and internet access. No development tools, hosting account, cloud store or signing key are assumed.

<a name="reading-turns"></a>

Run one numbered invocation at a time in the stated shell. Continue only when its response agrees with the example; stop on unexpected errors. Angle brackets replace varying values; `...` marks omissions. Excerpts normalize paths, commit identities and terminal formatting. Bracketed prose describes effects rather than invented output. The [Generated references](guide-software.md#basis) take precedence for the native declarations.

<a name="setup"></a>

## 1. Begin in Ubuntu

<a name="open-shell"></a>

1. Open your Terminal application. Use [Bash](https://www.gnu.org/software/bash/manual/html_node/Invoking-Bash.html) for the exercise.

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

APT changes the system; the example work and selected toolchain are isolated. Already installed packages may report no changes. The qualification container reports a harmless apt-utils warning during fresh package installation.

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

1. Open the [reference manifest](../manuscript.md#software) and copy `origin.revision`, the exact reviewed 40-character software SHA. For a release, use its retained evidence instead. Bash [read](https://www.gnu.org/software/bash/manual/html_node/Bash-Builtins.html) collects that value.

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

2. Use [umask](https://www.gnu.org/software/bash/manual/html_node/Bourne-Shell-Builtins.html) to keep newly created rehearsal files private.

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

6. Use [git clone](https://git-scm.com/docs/git-clone) to acquire the public software repository.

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

## 3. Assemble the toolchain

<a name="read-pins"></a>

1. Inspect the tool configuration. Python runs the core, uv installs it, and Pandoc parses Markdown. Node is not needed here.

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

3. Install minisign to verify the release checksum list's signature.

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

The [mise release](https://mise.jdx.dev/installing-mise.html) will be verified before execution. The example uses a reviewed version rather than a moving installer.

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

17. Check the [mise](https://mise.jdx.dev/cli/) version. Ignore any upgrade suggestion during the pinned exercise.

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

18. Keep tools in the rehearsal's [mise directories](https://mise.jdx.dev/directories.html), not your ordinary installation.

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

1. Install the core package from this checkout with [mise exec](https://mise.jdx.dev/cli/exec.html) and [uv sync](https://docs.astral.sh/uv/reference/cli/#uv-sync).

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

5. Read GuavaJam's command list. [Generated distribution declarations](reference-distributions.md#versions) identify the installed implementations.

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

Confirm that the selected versions match the configuration and that the entry point belongs to the reviewed checkout. Stop here if you only need the installed software.

<a name="lab"></a>

## 4. Make a private draft

<a name="isolated-work"></a>

The following local author-to-reader journey needs no real publisher key, provider account or external storage.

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

3. Use [guavajam init](reference-command-init.md#usage) to create the work. The example has a Git identity and a new destination.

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

5. Use [git branch](https://git-scm.com/docs/git-branch) to inspect the current branch.

   Invoke this:

   ```bash
   git branch --show-current
   ```

   Expect exit code `0` with stdout like this ([recorded run](https://github.com/nashspence/guavajam/actions/runs/47118847940)):

   > ```text
   > guavajam
   > ```

   Notice the effects of:

   - `--show-current` prints the branch name. The administrative commit is on main; the publication branch is unborn.

<a name="composition"></a>

### Write a field note

<a name="manuscript"></a>

1. Write the field note. The front matter describes the work; the explicit anchor identifies the observation. See [source declarations](reference-source-contract.md#facts) and [work source](contract-work-source.md).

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

2. Use [git add](https://git-scm.com/docs/git-add) to stage the intended source.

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

6. Use [git commit](https://git-scm.com/docs/git-commit) to retain an unsigned draft.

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

## 5. Accept the first edition

<a name="support"></a>

For more complex source, see [supporting documents](contract-supporting.md), [media](contract-media.md), [resource export](reference-command-resources.md) and [source declarations](reference-source-contract.md#facts).

<a name="key"></a>

1. Use [ssh-keygen](https://man.openbsd.org/ssh-keygen) to create a disposable publisher key outside the work. Never reuse this unprotected example key.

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

## 6. Become a reader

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

2. Give the reader a separate clone of the publication branch.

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

## 7. Correct the note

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

9. Repeat catalog export. The existing output file supplies the continuity baseline.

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

## 8. Try returning to older history

<a name="retain-copy"></a>

1. Use [cp](https://www.gnu.org/software/coreutils/manual/html_node/cp-invocation.html) to save the retained catalog before attempting a rollback.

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

Keep SETUP and LAB to inspect or resume. Exit the tool shell, then the setup shell, when finished. Remove the rehearsal directories and disposable key when no longer needed. Ubuntu packages installed through APT remain installed.

<a name="continue"></a>

Next: [follow a real publication](guide-publish.md), [add external assets](guide-assets.md), or [preserve an edition](guide-preserve.md). See [publication history](contract-publication.md) and [software and releases](guide-software.md).
