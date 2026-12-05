---
title: Installation
abstract: "Installation of GuavaJam and its selected tools."
metadata:
  type: workflow
  component: guavajam
  basis: authored
  architecture: "x86-64"
  os: "ubuntu 24.04"
  shell: "dash"
---

<a name="metadata"></a>

<a name="start"></a>

I used a coding agent to record installation of GuavaJam in a separate setup directory. The system `/bin/sh` resolved to dash. The installed tools were checked inside a recorder-created script; no work was created.

<a name="limits"></a>

I began from the pinned minimal image `ubuntu@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391` on linux/amd64. Before the recorded commands, the fixture added only sudo and a disposable non-root user with sudo permission. Git, mise, curl, Minisign, uv, Pandoc, SSH key generation, Python and Node were initially absent. Bash remained a base package. Package repositories and internet access were available. The [receipt](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json) retains package inventories, the resolved shell and the exact selected software. These starting conditions do not describe the separate browser or external-file exercises.

<a name="reading-turns"></a>

The numbered command groups and their completed exit codes come from the linked fresh recording. *stdout* is normal output; *stderr* carries diagnostics, progress and prompts. The recorder supplied the input files and retained both streams, including empty ones. Angle brackets normalize varying paths or identities, `...` marks omitted lines or line endings, and terminal color codes are removed from excerpts; line-end whitespace is trimmed. The linked receipt retains the complete unnormalized streams. Script-backed shell transitions are completed script calls; no separate interactive prompt was observed.

<a name="setup"></a>

## 1. Ubuntu session

<a name="open-shell"></a>

The [software-owned fixture](https://github.com/nashspence/guavajam/blob/e85a5703572120469f86bda6f99217dce0b68080/tests/repository/workflow_installation.py) launched a fresh noninteractive `/bin/sh` script with an explicitly supplied environment. This launch was recorder setup, not a numbered interactive command. The scripts under `/record/` were prepared by that fixture.

<a name="preflight-1"></a>

1. I read the [operating-system identification file](https://www.freedesktop.org/software/systemd/man/latest/os-release.html) with [cat](https://www.gnu.org/software/coreutils/manual/html_node/cat-invocation.html).

   ```sh
   cat /etc/os-release
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard output excerpt:

   > ```text
   > PRETTY_NAME="Ubuntu 24.04.5 LTS"
   > NAME="Ubuntu"
   > VERSION_ID="24.04"
   > VERSION="24.04.5 LTS (Noble Numbat)"
   > VERSION_CODENAME=noble
   > ID=ubuntu
   > ID_LIKE=debian
   > HOME_URL="https://www.ubuntu.com/"
   > SUPPORT_URL="https://help.ubuntu.com/"
   > BUG_REPORT_URL="https://bugs.launchpad.net/ubuntu/"
   > PRIVACY_POLICY_URL="https://www.ubuntu.com/legal/terms-and-policies/privacy-policy"
   > UBUNTU_CODENAME=noble
   > LOGO=ubuntu-logo
   > ```

   Notes:

   - `/etc/os-release` identifies the installed distribution. The recorded system was Ubuntu 24.04.

<a name="preflight-2"></a>

2. I used [uname](https://www.gnu.org/software/coreutils/manual/html_node/uname-invocation.html) to identify the architecture.

   ```sh
   uname -m
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard output excerpt:

   > ```text
   > x86_64
   > ```

   Notes:

   - `-m` prints the machine type. The recorded architecture was x86-64 (reported as `x86_64`).

<a name="system-changes"></a>

APT, Ubuntu’s package manager, changed the disposable container. The selected tools had their own setup directory. The linked streams retain the actual package-manager diagnostics.

<a name="apt-update"></a>

3. I refreshed Ubuntu's package indexes with [apt-get](https://manpages.ubuntu.com/manpages/noble/en/man8/apt-get.8.html). [sudo](https://www.sudo.ws/docs/man/sudo.man/) requested administrator permission.

   ```sh
   sudo apt-get update
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard output excerpt:

   > ```text
   > Hit:1 http://archive.ubuntu.com/ubuntu noble InRelease
   > Hit:2 http://security.ubuntu.com/ubuntu noble-security InRelease
   > Hit:3 http://archive.ubuntu.com/ubuntu noble-updates InRelease
   > Hit:4 http://archive.ubuntu.com/ubuntu noble-backports InRelease
   > Reading package lists...
   > ```

   Notes:

   - `update` refreshes package information, not installed packages.

<a name="certificates"></a>

### HTTPS access

<a name="ca-install"></a>

1. I installed the certificate bundle needed to verify HTTPS servers.

   ```sh
   sudo apt-get install --yes --no-install-recommends ca-certificates
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard output excerpt:

   > ```text
   > Reading package lists...
   > Building dependency tree...
   > Reading state information...
   > The following additional packages will be installed:
   >   libssl3t64 openssl
   > The following NEW packages will be installed:
   >   ca-certificates openssl
   > The following packages will be upgraded:
   >   libssl3t64
   > ...
   > 112 added, 0 removed; done.
   > Running hooks in /etc/ca-certificates/update.d...
   > done.
   > Processing triggers for libc-bin (2.39-0ubuntu8.12) ...
   > ```

   Standard error excerpt:

   > ```text
   > debconf: delaying package configuration, since apt-utils is not installed
   > ```

   Notes:

   - `install` installs the named package.
   - `--yes` accepts installation.
   - `--no-install-recommends` omits recommended but non-required packages.
   - `ca-certificates` supplies trusted root certificates.

<a name="git-tool"></a>

### Git

<a name="git-install"></a>

1. I installed Git to obtain source and record editions.

   ```sh
   sudo apt-get install --yes --no-install-recommends git
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard output excerpt:

   > ```text
   > Reading package lists...
   > Building dependency tree...
   > Reading state information...
   > The following additional packages will be installed:
   >   git-man libbrotli1 libcurl3t64-gnutls liberror-perl libexpat1
   >   libgdbm-compat4t64 libgdbm6t64 libgssapi-krb5-2 libk5crypto3 libkeyutils1
   >   libkrb5-3 libkrb5support0 libldap2 libnghttp2-14 libperl5.38t64 libpsl5t64
   >   librtmp1 libsasl2-2 libsasl2-modules-db libssh-4 perl perl-modules-5.38
   > Suggested packages:
   > ...
   > Setting up libcurl3t64-gnutls:amd64 (8.5.0-2ubuntu10.16) ...
   > Setting up liberror-perl (0.17029-2) ...
   > Setting up git (1:2.43.0-1ubuntu7.5) ...
   > Processing triggers for libc-bin (2.39-0ubuntu8.12) ...
   > ```

   Standard error excerpt:

   > ```text
   > debconf: delaying package configuration, since apt-utils is not installed
   > ```

   Notes:

   - `git` selects Ubuntu's Git package.

<a name="git-check"></a>

2. I checked [Git](https://git-scm.com/docs/git) before using it.

   ```sh
   git --version
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard output excerpt:

   > ```text
   > git version 2.43.0
   > ```

   Notes:

   - `--version` reports the installed version. SSH signing requires Git 2.34 or later.

<a name="selected"></a>

## 2. Source checkout

<a name="choose-code"></a>

1. I supplied the selected 40-character commit ID using a prompt written to stderr and `read` from the recorder’s input file. The selected revision was `e85a5703572120469f86bda6f99217dce0b68080`. A commit ID identifies saved source; it does not establish trust.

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

   - `printf` writes the prompt to stderr. `IFS= read -r CODE` reads the supplied line without trimming whitespace or treating backslashes as escapes.

<a name="setup-directory-1"></a>

2. I used [umask](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html) to keep newly created setup files private.

   ```sh
   umask 077
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `077` excludes group and other-user permissions.

<a name="setup-directory-2"></a>

3. I used [mktemp](https://www.gnu.org/software/coreutils/manual/html_node/mktemp-invocation.html) to create a separate setup directory.

   ```sh
   SETUP=$(mktemp -d "$HOME/guavajam-setup.XXXXXX")
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `-d` creates a directory; the six X characters are replaced with a random suffix.
   - `SETUP=$(...)` saves the path returned by [command substitution](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html); `$HOME` is the home directory.

<a name="setup-directory-3"></a>

4. I displayed the setup directory with [printf](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html).

   ```sh
   printf '%s\n' "$SETUP"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard output excerpt:

   > ```text
   > <SETUP>
   > ```

   Notes:

   - `'%s\n'` prints one string and a newline; `"$SETUP"` expands the saved path as one argument.

<a name="clone-code-1"></a>

5. I chose a new path for the software checkout.

   ```sh
   SOFTWARE="$SETUP/guavajam"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `SOFTWARE` names a directory inside `SETUP`; the assignment creates no directory.

<a name="clone-code-2"></a>

6. I used [git clone](https://git-scm.com/docs/git-clone) to copy the public software repository. A *repository* holds files and their saved Git history; a *clone* is a local copy of it.

   ```sh
   git clone https://github.com/nashspence/guavajam.git "$SOFTWARE"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard error excerpt:

   > ```text
   > Cloning into '<SOFTWARE>'...
   > ```

   Notes:

   - The first operand is the repository URL; the second is the new checkout destination.

<a name="checkout-code-1"></a>

7. I used [cd](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html) to enter the new checkout.

   ```sh
   cd "$SOFTWARE"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `"$SOFTWARE"` becomes the current working directory.

<a name="checkout-code-2"></a>

8. I fetched the exact selected source and checked it out detached from a moving branch.

   ```sh
   git fetch --no-tags origin "$CODE"
   git checkout --detach "$CODE"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard error excerpt:

   > ```text
   > From https://github.com/nashspence/guavajam
   >  * branch            <CODE> -> FETCH_HEAD
   > HEAD is now at e85a570 Record current POSIX installation and workflow evidence (#181)
   > ```

   Notes:

   - `git fetch --no-tags origin "$CODE"` obtains that exact revision; `git checkout --detach` selects it without updating a branch.

<a name="check-code"></a>

9. I used [git rev-parse](https://git-scm.com/docs/git-rev-parse) to confirm the checked-out identity.

   ```sh
   git rev-parse HEAD
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard output excerpt:

   > ```text
   > <CODE>
   > ```

   Notes:

   - `HEAD` identifies the selected commit; the printed SHA matched `CODE`.

<a name="toolchain"></a>

## 3. Required tools

<a name="read-pins"></a>

1. I inspected the tool configuration. Its *pins* select exact tool versions. Python runs the core, uv installs Python packages, and Pandoc reads the structure of Markdown, the text format used for the work. Node is not needed for this installation.

   ```sh
   cat mise.toml
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard output excerpt:

   > ```text
   > [tools]
   > python = "3.12.12"
   > uv = "0.11.24"
   > node = "24.10.0"
   > pandoc = "3.12.1"
   > ```

   Notes:

   - `mise.toml` records the pinned versions.

<a name="mise-tool"></a>

### mise

<a name="curl-install"></a>

1. I installed curl to retrieve release files over HTTPS.

   ```sh
   sudo apt-get install --yes --no-install-recommends curl
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard output excerpt:

   > ```text
   > Reading package lists...
   > Building dependency tree...
   > Reading state information...
   > The following additional packages will be installed:
   >   libcurl4t64
   > The following NEW packages will be installed:
   >   curl libcurl4t64
   > 0 upgraded, 2 newly installed, 0 to remove and 7 not upgraded.
   > Need to get 571 kB of archives.
   > ...
   > Unpacking curl (8.5.0-2ubuntu10.16) ...
   > Setting up libcurl4t64:amd64 (8.5.0-2ubuntu10.16) ...
   > Setting up curl (8.5.0-2ubuntu10.16) ...
   > Processing triggers for libc-bin (2.39-0ubuntu8.12) ...
   > ```

   Standard error excerpt:

   > ```text
   > debconf: delaying package configuration, since apt-utils is not installed
   > ```

   Notes:

   - `curl` selects the downloader package.

<a name="curl-check"></a>

2. I checked [curl](https://curl.se/docs/manpage.html) before downloading the mise release.

   ```sh
   curl --version
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard output excerpt:

   > ```text
   > curl 8.5.0 (x86_64-pc-linux-gnu) libcurl/8.5.0 OpenSSL/3.0.13 zlib/1.3 brotli/1.1.0 zstd/1.5.5 libidn2/2.3.7 libpsl/0.21.2 (+libidn2/2.3.7) libssh/0.10.6/openssl/zlib nghttp2/1.59.0 librtmp/2.3 OpenLDAP/2.6.10
   > Release-Date: 2023-12-06, security patched: 8.5.0-2ubuntu10.16
   > Protocols: dict file ftp ftps gopher gophers http https imap imaps ldap ldaps mqtt pop3 pop3s rtmp rtsp scp sftp smb smbs smtp smtps telnet tftp
   > Features: alt-svc AsynchDNS brotli GSS-API HSTS HTTP2 HTTPS-proxy IDN IPv6 Kerberos Largefile libz NTLM PSL SPNEGO SSL threadsafe TLS-SRP UnixSockets zstd
   > ```

<a name="minisign-install"></a>

3. I installed minisign to verify the release checksum list’s signature. A *checksum* is calculated from a file’s bytes. A *digital signature* allows verification that the list was signed by a particular key and has not changed since signing.

   ```sh
   sudo apt-get install --yes --no-install-recommends minisign
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard output excerpt:

   > ```text
   > Reading package lists...
   > Building dependency tree...
   > Reading state information...
   > The following additional packages will be installed:
   >   libsodium23
   > The following NEW packages will be installed:
   >   libsodium23 minisign
   > 0 upgraded, 2 newly installed, 0 to remove and 7 not upgraded.
   > Need to get 179 kB of archives.
   > ...
   > Unpacking minisign (0.11-1) ...
   > Setting up libsodium23:amd64 (1.0.18-1ubuntu0.24.04.1) ...
   > Setting up minisign (0.11-1) ...
   > Processing triggers for libc-bin (2.39-0ubuntu8.12) ...
   > ```

   Standard error excerpt:

   > ```text
   > debconf: delaying package configuration, since apt-utils is not installed
   > ```

   Notes:

   - `minisign` selects the signature-verification package.

<a name="minisign-check"></a>

4. I checked [minisign](https://jedisct1.github.io/minisign/) before verifying the release.

   ```sh
   minisign -v
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard output excerpt:

   > ```text
   > minisign 0.11
   > ```

   Notes:

   - `-v` displays its version.

<a name="mise-purpose"></a>

mise manages the selected tool versions. I used a particular [mise release](https://mise.jdx.dev/installing-mise.html).

<a name="mise-location-1"></a>

5. I selected [mise 2026.11.0](https://github.com/jdx/mise/releases/tag/v2026.11.0) and used [mkdir](https://www.gnu.org/software/coreutils/manual/html_node/mkdir-invocation.html) to separate downloads from executables.

   ```sh
   mkdir "$SETUP/download" "$SETUP/bin"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - The two operands are new directories inside the rehearsal's setup.

<a name="mise-location-2"></a>

6. I entered the download directory.

   ```sh
   cd "$SETUP/download"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   > *[No stdout or stderr.]*

<a name="mise-location-3"></a>

7. I saved the reviewed mise release URL.

   ```sh
   MISE_RELEASE=https://github.com/jdx/mise/releases/download/v2026.11.0
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `MISE_RELEASE` selects version 2026.11.0; no network request has been made.

<a name="mise-location-4"></a>

8. I selected the Linux x86-64 binary's filename.

   ```sh
   MISE_ASSET=mise-v2026.11.0-linux-x64
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `MISE_ASSET` identifies the asset for the architecture checked earlier.

<a name="mise-download-1"></a>

9. I downloaded the release executable without executing it.

   ```sh
   curl --fail --location --remote-name "$MISE_RELEASE/$MISE_ASSET"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard error excerpt:

   > ```text
   >   % Total    % Received % Xferd  Average Speed   Time    Time     Time  Current
   >                                  Dload  Upload   Total   Spent    Left  Speed
   >
   >   0     0    0     0    0     0      0      0 --:--:-- --:--:-- --:--:--     0
   >   0     0    0     0    0     0      0      0 --:--:-- --:--:-- --:--:--     0
   >
   >  25  167M   25 43.5M    0     0  87.2M      0  0:00:01 --:--:--  0:00:01 87.2M
   >  95  167M   95  160M    0     0   107M      0  0:00:01  0:00:01 --:--:--  117M
   > 100  167M  100  167M    0     0  94.6M      0  0:00:01  0:00:01 --:--:-- 97.5M
   > ```

   Notes:

   - `--fail` rejects HTTP errors; `--location` follows redirects.
   - `--remote-name` saves the original filename; the URL combines the release and asset.

<a name="mise-download-2"></a>

10. I downloaded the checksum list for that release.

    ```sh
    curl --fail --location --remote-name "$MISE_RELEASE/SHASUMS256.txt"
    ```

    Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

    Standard error excerpt:

    > ```text
    >   % Total    % Received % Xferd  Average Speed   Time    Time     Time  Current
    >                                  Dload  Upload   Total   Spent    Left  Speed
    >
    >   0     0    0     0    0     0      0      0 --:--:-- --:--:-- --:--:--     0
    >   0     0    0     0    0     0      0      0 --:--:-- --:--:-- --:--:--     0
    >
    > 100  3688  100  3688    0     0  45681      0 --:--:-- --:--:-- --:--:-- 45681
    > ```

    Notes:

    - `SHASUMS256.txt` declares file hashes.

<a name="mise-download-3"></a>

11. I downloaded the checksum list's detached signature.

    ```sh
    curl --fail --location --remote-name "$MISE_RELEASE/SHASUMS256.txt.minisig"
    ```

    Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

    Standard error excerpt:

    > ```text
    >   % Total    % Received % Xferd  Average Speed   Time    Time     Time  Current
    >                                  Dload  Upload   Total   Spent    Left  Speed
    >
    >   0     0    0     0    0     0      0      0 --:--:-- --:--:-- --:--:--     0
    >   0     0    0     0    0     0      0      0 --:--:-- --:--:-- --:--:--     0
    >
    > 100   309  100   309    0     0   3985      0 --:--:-- --:--:-- --:--:--  3985
    > ```

    Notes:

    - `SHASUMS256.txt.minisig` is the signature, not the trusted key.

<a name="mise-signature"></a>

12. I verified the checksum list using the public key independently published in mise's [manual installation instructions](https://mise.jdx.dev/installing-mise.html#manual-download).

    ```sh
    minisign -Vm SHASUMS256.txt \
      -P RWTC3g8W3z4RZK3V3qv7fa1QY4JEWyBtqIHW+85QlJpZc5yG+uNYNBSZ
    ```

    Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

    Standard output excerpt:

    > ```text
    > Signature and comment signature verified
    > Trusted comment: timestamp:1793719086	file:SHASUMS256.txt	hashed
    > ```

    Notes:

    - `-V` verifies; `-m SHASUMS256.txt` identifies the signed file.
    - `-P` supplies the independently selected public key.

<a name="mise-checksum"></a>

13. I used [sha256sum](https://www.gnu.org/software/coreutils/manual/html_node/sha2-utilities.html) to verify the binary against the signed list.

    ```sh
    sha256sum --check --ignore-missing SHASUMS256.txt
    ```

    Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

    Standard output excerpt:

    > ```text
    > ./mise-v2026.11.0-linux-x64: OK
    > ```

    Notes:

    - `--check` checks listed hashes; `--ignore-missing` skips release assets not downloaded.
    - The selected executable reported OK.

<a name="mise-install-1"></a>

14. After both checks succeeded, I copied the verified binary with [install](https://www.gnu.org/software/coreutils/manual/html_node/install-invocation.html).

    ```sh
    install -m 0755 "$MISE_ASSET" "$SETUP/bin/mise"
    ```

    Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

    > *[No stdout or stderr.]*

    Notes:

    - `-m 0755` gives the copy executable permissions.
    - The operands select the downloaded asset and its new path as `mise`.

<a name="mise-install-2"></a>

15. I used shell [export](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html) to put the private bin directory first on the command search path.

    ```sh
    export PATH="$SETUP/bin:$PATH"
    ```

    Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

    > *[No stdout or stderr.]*

    Notes:

    - `PATH="$SETUP/bin:$PATH"` prepends the directory; child processes inherit the new value.

<a name="mise-version-1"></a>

16. I used shell [command](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html) to check the executable selected by the shell.

    ```sh
    command -v mise
    ```

    Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

    Standard output excerpt:

    > ```text
    > <SETUP>/bin/mise
    > ```

    Notes:

    - `-v` reports the command location rather than executing it. The observed path was inside `SETUP/bin`.

<a name="mise-version-2"></a>

17. I checked the [mise](https://mise.jdx.dev/cli/) version.

    ```sh
    mise --version
    ```

    Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

    Standard output excerpt:

    > ```text
    > 2026.11.0 linux-x64 (2026-11-03)
    > ```

    Standard error excerpt:

    > ```text
    > mise WARN  mise version 2026.12.2 available
    > mise WARN  To update, run mise self-update
    > ```

<a name="mise-state-1"></a>

18. I kept the selected tools in this setup’s own [mise directories](https://mise.jdx.dev/directories.html).

    ```sh
    export MISE_DATA_DIR="$SETUP/mise/data"
    ```

    Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

    > *[No stdout or stderr.]*

    Notes:

    - `MISE_DATA_DIR` is where mise installs tools.

<a name="mise-state-2"></a>

19. I isolated the configuration directory.

    ```sh
    export MISE_CONFIG_DIR="$SETUP/mise/config"
    ```

    Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

    > *[No stdout or stderr.]*

    Notes:

    - `MISE_CONFIG_DIR` selects the local configuration.

<a name="mise-state-3"></a>

20. I isolated the cache.

    ```sh
    export MISE_CACHE_DIR="$SETUP/mise/cache"
    ```

    Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

    > *[No stdout or stderr.]*

    Notes:

    - `MISE_CACHE_DIR` selects cached downloads and related data.

<a name="mise-state-4"></a>

21. I isolated local state.

    ```sh
    export MISE_STATE_DIR="$SETUP/mise/state"
    ```

    Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

    > *[No stdout or stderr.]*

    Notes:

    - `MISE_STATE_DIR` selects state, including trust decisions. These exports do not edit shell startup files.

<a name="trust-config-1"></a>

22. I returned to the reviewed software checkout.

    ```sh
    cd "$SOFTWARE"
    ```

    Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

    > *[No stdout or stderr.]*

<a name="trust-config-2"></a>

23. I used [mise trust](https://mise.jdx.dev/cli/trust.html) after reviewing the configuration.

    ```sh
    mise trust
    ```

    Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

    Standard error excerpt:

    > ```text
    > mise trusted ~/guavajam-setup.cLGLEf/guavajam
    > ```

    Notes:

    - Trust authorizes mise to use the checkout's configuration; it does not edit `mise.toml`.

<a name="trust-config-3"></a>

24. I excluded Node from this core-only exercise.

    ```sh
    export MISE_DISABLE_TOOLS=node
    ```

    Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

    > *[No stdout or stderr.]*

    Notes:

    - `MISE_DISABLE_TOOLS=node` disables that tool for this shell and its children.

<a name="python"></a>

### Python runtime

<a name="python-install"></a>

1. I installed Python, the language the core runs in, with [mise install](https://mise.jdx.dev/cli/install.html).

   ```sh
   mise install python
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard error excerpt:

   > ```text
   > mise by @jdx – installing 1 tool
   > mise python@3.12.12 Python 3.12.12
   > mise ✓ python@3.12.12  3.0s  cpython-3.12.12+20260211-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz
   > mise ████████████████ 1/1 · installed 1 tool in 3.0s
   > ```

   Notes:

   - The bare tool name `python` selects the version in the reviewed configuration.

<a name="python-where"></a>

2. I located Python with [mise where](https://mise.jdx.dev/cli/where.html).

   ```sh
   mise where python
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard output excerpt:

   > ```text
   > <SETUP>/mise/data/installs/python/3.12.12
   > ```

   Notes:

   - The `python` operand selects the configured tool's installation directory.

<a name="uv"></a>

### uv package manager

<a name="uv-install"></a>

1. I installed uv, the Python package installer.

   ```sh
   mise install uv
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard error excerpt:

   > ```text
   > mise by @jdx – installing 1 tool
   > mise ✓ uv@0.11.24  2.3s  uv-x86_64-unknown-linux-gnu.tar.gz
   > mise ████████████████ 1/1 · installed 1 tool in 2.3s
   > ```

   Notes:

   - `uv` selects the pinned installer.

<a name="uv-where"></a>

2. I located the installed uv.

   ```sh
   mise where uv
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard output excerpt:

   > ```text
   > <SETUP>/mise/data/installs/uv/0.11.24
   > ```

<a name="pandoc"></a>

### Pandoc parser

<a name="pandoc-install"></a>

1. I installed Pandoc, which parses the work's Markdown.

   ```sh
   mise install pandoc
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard error excerpt:

   > ```text
   > mise by @jdx – installing 1 tool
   > mise ✓ pandoc@3.12.1  1.7s  pandoc-3.12.1-linux-amd64.tar.gz
   > mise ████████████████ 1/1 · installed 1 tool in 1.7s
   > ```

   Notes:

   - `pandoc` selects the pinned parser.

<a name="pandoc-where"></a>

2. I located the installed Pandoc.

   ```sh
   mise where pandoc
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard output excerpt:

   > ```text
   > <SETUP>/mise/data/installs/pandoc/3.12.1
   > ```

<a name="package"></a>

### GuavaJam

<a name="install"></a>

1. I installed the core package from this checkout with [mise exec](https://mise.jdx.dev/cli/exec.html) and [uv sync](https://docs.astral.sh/uv/reference/cli/#uv-sync). uv creates a *virtual environment*, a directory that keeps this installation’s Python packages together.

   ```sh
   mise exec -- uv sync --locked --package guavajam --no-dev
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard error excerpt:

   > ```text
   > Using CPython 3.12.12 interpreter at: <SETUP>/mise/data/installs/python/3.12.12/bin/python3
   > Creating virtual environment at: .venv
   > Resolved 17 packages in 0.86ms
   >    Building guavajam @ file://<SOFTWARE>
   > Downloading pillow (6.8MiB)
   > Downloading av (33.4MiB)
   >  Downloaded pillow
   >  Downloaded av
   >       Built guavajam @ file://<SOFTWARE>
   > ...
   >  + av==19.0.2
   >  + guavajam==0.1.0 (from file://<SOFTWARE>)
   >  + pillow==13.0.0
   >  + pyyaml==6.0.3
   > ```

   Notes:

   - `--` separates mise's options from the child command.
   - `--locked` rejects a required lockfile change.
   - `--package guavajam` selects the core workspace package; `--no-dev` omits development dependencies.

<a name="ssh-tool"></a>

### OpenSSH

<a name="ssh-install"></a>

1. I installed OpenSSH before creating a signing key. This is the final system-package installation.

   ```sh
   sudo apt-get install --yes --no-install-recommends openssh-client
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard output excerpt:

   > ```text
   > Reading package lists...
   > Building dependency tree...
   > Reading state information...
   > The following additional packages will be installed:
   >   adduser libbsd0 libcbor0.10 libedit2 libfido2-1
   > Suggested packages:
   >   liblocale-gettext-perl cron quota ecryptfs-utils keychain libpam-ssh
   >   monkeysphere ssh-askpass
   > Recommended packages:
   > ...
   > Setting up libbsd0:amd64 (0.12.1-1build1.1) ...
   > Setting up libedit2:amd64 (3.1-20230828-1build1) ...
   > Setting up openssh-client (1:9.6p1-3ubuntu13.20) ...
   > Processing triggers for libc-bin (2.39-0ubuntu8.12) ...
   > ```

   Standard error excerpt:

   > ```text
   > debconf: delaying package configuration, since apt-utils is not installed
   > ```

   Notes:

   - `openssh-client` provides `ssh-keygen` for signing and verification.

<a name="ssh-check"></a>

2. I confirmed that the signing utility is available.

   ```sh
   command -v ssh-keygen
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard output excerpt:

   > ```text
   > /usr/bin/ssh-keygen
   > ```

<a name="enter-tools"></a>

### Tool environment

<a name="environment-1"></a>

1. I made the selected source paths available to the next shell.

   ```sh
   export CODE SOFTWARE SETUP
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `export CODE SOFTWARE SETUP` passes the existing values to child processes.

<a name="environment-2"></a>

2. I put the installed GuavaJam entry point on the shell's command path.

   ```sh
   export PATH="$SOFTWARE/.venv/bin:$PATH"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `.venv/bin` contains commands installed by uv.

<a name="environment-3"></a>

3. I ran the recorder-created installed-tool script through mise and waited for it to complete.

   ```sh
   mise exec -- /bin/sh /record/installed/session.sh
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `mise exec --` starts the prepared `/bin/sh` script in the selected tool environment. The script checks the installed commands and completes before the recording continues.

<a name="check-tools"></a>

### Tool identities

<a name="check-guavajam-1"></a>

1. I checked the selected [Python](https://docs.python.org/3/using/cmdline.html) runtime.

   ```sh
   python --version
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard output excerpt:

   > ```text
   > Python 3.12.12
   > ```

<a name="check-guavajam-2"></a>

2. I checked the selected [uv](https://docs.astral.sh/uv/reference/cli/) executable.

   ```sh
   uv --version
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard output excerpt:

   > ```text
   > uv 0.11.24 (x86_64-unknown-linux-gnu)
   > ```

<a name="check-guavajam-3"></a>

3. I checked the selected [Pandoc](https://pandoc.org/MANUAL.html) parser.

   ```sh
   pandoc --version
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard output excerpt:

   > ```text
   > pandoc 3.12.1
   > Features: +server +lua
   > Scripting engine: Lua 5.4
   > User data directory: /home/reader/.local/share/pandoc
   > Copyright (C) 2006-2025 John MacFarlane. Web:  https://pandoc.org
   > This is free software; see the source for copying conditions. There is no
   > warranty, not even for merchantability or fitness for a particular purpose.
   > ```

<a name="check-guavajam-4"></a>

4. I located the installed GuavaJam command.

   ```sh
   command -v guavajam
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard output excerpt:

   > ```text
   > <SOFTWARE>/.venv/bin/guavajam
   > ```

   Notes:

   - The reported path was in the reviewed checkout's virtual environment.

<a name="check-guavajam-5"></a>

5. I read GuavaJam's command list. [Distribution declarations](reference-distributions.md#versions) identify the installed implementations.

   ```sh
   guavajam --help
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/installation/receipt.json)).

   Standard output excerpt:

   > ```text
   > usage: guavajam COMMAND [arguments]
   >
   > Installed entry point; repository commands use the caller's Git root.
   >
   > positional arguments:
   >   {validate-sources,verify-assets,check-publications,publication-check,publication-prepare,prepare-asset,assets,asset-workflow,assets-qualify,assets-release,asset-policy,asset-pin,gateway,archive,catalog-export,init,resources}
   >
   > options:
   >   -h, --help            show this help message and exit
   > ```

   Notes:

   - `--help` prints the entry point's supported commands rather than changing a work.

<a name="scope"></a>

The selected tools matched the configuration, and GuavaJam was located inside the reviewed checkout. `SETUP` and `CODE` identified this installation. The recorded shell calls used recorder-created scripts under `/record/`; they were not interactive shell launches. The receipt identifies dash and retains the base package inventory, including Bash.

<a name="finish"></a>

## Retained installation

<a name="retained-setup"></a>

The checkout and tools remained in the setup directory. Leaving the tool shell and the setup shell does not remove those files. Removing the directory removes its local tools and checkout, but not Ubuntu packages installed through APT. [Session setup](guide-resume.md) records reuse of the installation.

<a name="continue"></a>

Related workflows: [Example publication](guide-compose.md), [Checking a publication](guide-publish.md) and [Optional tools](guide-tools.md). The [configuration spec](contract-configuration.md) describes the settings and command wrappers.
