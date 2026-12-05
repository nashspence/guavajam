---
title: Browser search setup
abstract: "Installation and selection of the browser search runtime."
metadata:
  type: workflow
  component: a-guavajam-static-website-generator
  basis: authored
  architecture: "x86-64"
  os: "ubuntu 24.04"
  shell: "dash"
---

<a name="metadata"></a>

<a name="start"></a>

I used a coding agent to prepare the browser search runtime for a generated site. A *runtime* is the code that runs search inside the browser. The generator can also produce static lists and downloadable search databases without it.

<a name="inputs"></a>

I recorded this setup separately on Ubuntu 24.04 with dash, an installed website generator and the exact reviewed checkout named by `SOFTWARE`. Internet access was available. This exercise did not run inside the minimal installation container or change the selected source. [Optional tools](guide-tools.md) records the separate package-installation exercise.

<a name="observations"></a>

The [workflow record](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/search/receipt.json) begins with Python, uv, Pandoc and mise available, no Node installation in its separate mise directory, and no JavaScript packages in the checkout. The numbered invocations and responses are from the linked recording. *stdout* is normal command output; *stderr* carries diagnostics and progress. An *exit code* reports the outcome of a completed command; `0` normally means success. Angle brackets replace varying values, `...` marks omissions, and bracketed prose describes effects rather than terminal text. The retained record normalizes paths, commit IDs and terminal formatting.

<a name="node-tools"></a>

## Runtime installation

<a name="software-directory"></a>

1. I returned to the reviewed software checkout. Its configuration selects the versions used below.

   ```sh
   cd "$SOFTWARE"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/search/receipt.json)).

   > *[No stdout or stderr.]*

<a name="install-node"></a>

2. I used [mise install](https://mise.jdx.dev/cli/install.html) to obtain the Node version selected by this checkout. Node runs the package-download tool; the completed site will run search in the browser.

   ```sh
   MISE_DISABLE_TOOLS= mise install node
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/search/receipt.json)).

   Standard error excerpt:

   > ```text
   > mise by @jdx – installing 1 tool
   > mise node@24.10.0 v24.10.0
   > mise node@24.10.0 11.6.1
   > mise ✓ node@24.10.0  1.1s  node-v24.10.0-linux-x64.tar.gz
   > mise ████████████████ 1/1 · installed 1 tool in 1.1s
   > ```

   Notes:

   - `MISE_DISABLE_TOOLS=` clears the earlier Node exclusion for this invocation only.
   - `node` selects the version in `mise.toml`; it does not ask for the latest version.
   - An already installed version may produce less output.

<a name="check-node"></a>

3. I checked the selected Node version before using its package tool.

   ```sh
   MISE_DISABLE_TOOLS= mise exec -- node --version
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/search/receipt.json)).

   Standard output excerpt:

   > ```text
   > v24.10.0
   > ```

   Notes:

   - `mise exec --` runs the command with the selected tool versions.
   - The displayed version agreed with the reviewed checkout’s configuration.

<a name="install-runtime"></a>

4. I downloaded the browser packages using [npm ci](https://docs.npmjs.com/cli/v11/commands/npm-ci/). npm reads the *lockfile*, the saved list of exact package versions and download identities. This command replaces the checkout’s JavaScript package directory and leaves out development and test packages.

   ```sh
   MISE_DISABLE_TOOLS= mise exec -- npm ci --omit=dev --ignore-scripts --no-audit --no-fund
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/search/receipt.json)).

   Standard output excerpt:

   > ```text
   >
   > added 2 packages in 296ms
   > ```

   Notes:

   - `ci` installs the locked selection instead of rewriting it.
   - `--omit=dev` leaves out development packages; `--ignore-scripts` prevents package installation scripts from running.
   - `--no-audit --no-fund` omits the automatic audit and funding reports.
   - The linked record also retains stderr. Network settings can add diagnostics without changing the selected packages.

<a name="select-runtime"></a>

## Runtime selection

<a name="runtime-directory"></a>

1. I set the location of the installed SQLite browser files. *SQLite* is the database system used for search records; *WebAssembly* is a format for code that a browser can run.

   ```sh
   export GUAVAJAM_SQLITE_WASM_DIR="$SOFTWARE/node_modules/@sqlite.org/sqlite-wasm/dist"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/search/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `export` makes the setting available to commands started from this shell.
   - The directory supplies `index.mjs` and `sqlite3.wasm`; the generator supplies the remaining search files.

<a name="runtime-files"></a>

2. I checked that both files are present in the selected directory.

   ```sh
   ls "$GUAVAJAM_SQLITE_WASM_DIR/index.mjs" "$GUAVAJAM_SQLITE_WASM_DIR/sqlite3.wasm"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/search/receipt.json)).

   Standard output excerpt:

   > ```text
   > /home/runner/work/guavajam/guavajam/node_modules/@sqlite.org/sqlite-wasm/dist/index.mjs
   > /home/runner/work/guavajam/guavajam/node_modules/@sqlite.org/sqlite-wasm/dist/sqlite3.wasm
   > ```

   Notes:

   - The listed paths belonged to this reviewed checkout.
   - A file listing checks presence. The locked installation and the generator’s checks supply further evidence about the files being used.

<a name="require-search"></a>

3. I required search to be available when generating the next site.

   ```sh
   export GUAVAJAM_REQUIRE_SEARCH=1
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/search/receipt.json)).

   > *[No stdout or stderr.]*

   Notes:

   - `1` makes missing required runtime files an error during generation.
   - This step sets a requirement; it does not rebuild an existing site.

<a name="ready"></a>

## Site generation

<a name="continue"></a>

The runtime is used in [Website generation and search](guide-read.md#site-example). The generator copies it into the site; the reader does not need the local Node installation. The [search spec](contract-search.md) describes search scopes and metadata fields.

<a name="return"></a>

The installed files persist after the shell closes, but the exported variables do not. [Session setup](guide-resume.md) records restoration of the tool environment; [runtime selection](#select-runtime) records the search-specific settings. The [configuration spec](contract-configuration.md) and [site command](reference-generator-site.md) describe the generator settings.
