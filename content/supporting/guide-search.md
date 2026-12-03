---
title: Prepare browser search
abstract: Add the selected browser runtime to an installed generator so newly built sites can offer search and metadata filters.
metadata:
  type: guided workflow
  component: a-guavajam-static-website-generator
  basis: authored
---

<a name="metadata"></a>

<a name="start"></a>

Prepare the extra browser code used to search a generated site and filter its documents. A plain Python installation of the generator can produce static lists and downloadable search databases. Interactive browser search also needs a *runtime*, the code that runs the search inside the reader’s browser. This workflow prepares that code for your next site build.

<a name="inputs"></a>

Start in the checked tool shell from [Add an optional tool](guide-tools.md), with the website generator installed and `SOFTWARE` still naming the reviewed source checkout. You need internet access for the downloads. If you closed that shell, first [return to your installed tools](guide-resume.md). Keep the selected source unchanged while following these steps.

<a name="observations"></a>

The [recorded setup experiment](https://github.com/nashspence/guavajam/blob/bbc74312a7bc0a6d64f3d2e3d25d342c27f3f6d1/review/documentation/search_setup_receipt.json) used Debian 13 on x86-64 with the selected Python, uv, Pandoc and mise versions already available. It began with no Node installation in its separate mise directory and no JavaScript packages in the checkout. The observations below cover this optional setup, not a new Ubuntu installation. Run one invocation at a time and stop on unexpected errors. *stdout* is normal command output; *stderr* often carries progress and diagnostics. An *exit code* of `0` reports success. Angle brackets replace varying paths and elapsed times; `...` marks omitted output.

<a name="node-tools"></a>

## Obtain the tools for browser search

<a name="software-directory"></a>

1. Return to the reviewed software checkout. Its configuration selects the versions used below.

   Invoke this:

   ```sh
   cd "$SOFTWARE"
   ```

   Expect exit code `0` with no stdout or stderr ([recorded setup](https://github.com/nashspence/guavajam/blob/bbc74312a7bc0a6d64f3d2e3d25d342c27f3f6d1/review/documentation/search_setup_receipt.json)):

   > *[No terminal output.]*

<a name="install-node"></a>

2. Use [mise install](https://mise.jdx.dev/cli/install.html) to obtain the Node version selected by this checkout. Node runs the package-download tool; the completed site will run search in the browser.

   Invoke this:

   ```sh
   MISE_DISABLE_TOOLS= mise install node
   ```

   Expect exit code `0` with a stderr excerpt like this ([recorded setup](https://github.com/nashspence/guavajam/blob/bbc74312a7bc0a6d64f3d2e3d25d342c27f3f6d1/review/documentation/search_setup_receipt.json)):

   > ```text
   > ...
   > mise node@24.10.0 v24.10.0
   > ...
   > ```

   Notice the effects of:

   - `MISE_DISABLE_TOOLS=` clears the earlier Node exclusion for this invocation only.
   - `node` selects the version in `mise.toml`; it does not ask for the latest version.
   - An already installed version may produce less output.

<a name="check-node"></a>

3. Check the selected Node version before using its package tool.

   Invoke this:

   ```sh
   MISE_DISABLE_TOOLS= mise exec -- node --version
   ```

   Expect exit code `0` with this stdout ([recorded setup](https://github.com/nashspence/guavajam/blob/bbc74312a7bc0a6d64f3d2e3d25d342c27f3f6d1/review/documentation/search_setup_receipt.json)):

   > ```text
   > v24.10.0
   > ```

   Notice the effects of:

   - `mise exec --` runs the command with the selected tool versions.
   - The displayed version must agree with the reviewed checkout’s configuration.

<a name="install-runtime"></a>

4. Download the browser packages using [npm ci](https://docs.npmjs.com/cli/v11/commands/npm-ci/). npm reads the *lockfile*, the saved list of exact package versions and download identities. This command replaces the checkout’s JavaScript package directory and leaves out development and test packages.

   Invoke this:

   ```sh
   MISE_DISABLE_TOOLS= mise exec -- npm ci --omit=dev --ignore-scripts --no-audit --no-fund
   ```

   Expect exit code `0` with stdout like this ([recorded setup](https://github.com/nashspence/guavajam/blob/bbc74312a7bc0a6d64f3d2e3d25d342c27f3f6d1/review/documentation/search_setup_receipt.json)):

   > ```text
   > added 2 packages in <elapsed time>
   > ```

   Notice the effects of:

   - `ci` installs the locked selection instead of rewriting it.
   - `--omit=dev` leaves out development packages; `--ignore-scripts` prevents package installation scripts from running.
   - `--no-audit --no-fund` omits the automatic audit and funding reports. Review the dependency choices in the retained lockfile.
   - The linked record also retains stderr. Network settings can add diagnostics without changing the selected packages.

<a name="select-runtime"></a>

## Select the files for the next build

<a name="runtime-directory"></a>

5. Tell the generator where to find the installed SQLite browser files. *SQLite* is the database system used for the generated search records; *WebAssembly* is a format for code that the browser can run.

   Invoke this:

   ```sh
   export GUAVAJAM_SQLITE_WASM_DIR="$SOFTWARE/node_modules/@sqlite.org/sqlite-wasm/dist"
   ```

   Expect exit code `0` with no stdout or stderr ([recorded setup](https://github.com/nashspence/guavajam/blob/bbc74312a7bc0a6d64f3d2e3d25d342c27f3f6d1/review/documentation/search_setup_receipt.json)):

   > *[No terminal output.]*

   Notice the effects of:

   - `export` makes the setting available to commands started from this shell.
   - The directory supplies `index.mjs` and `sqlite3.wasm`; the generator supplies the remaining search files.

<a name="runtime-files"></a>

6. Check that both files are present in the selected directory.

   Invoke this:

   ```sh
   ls "$GUAVAJAM_SQLITE_WASM_DIR/index.mjs" "$GUAVAJAM_SQLITE_WASM_DIR/sqlite3.wasm"
   ```

   Expect exit code `0` with stdout like this ([recorded setup](https://github.com/nashspence/guavajam/blob/bbc74312a7bc0a6d64f3d2e3d25d342c27f3f6d1/review/documentation/search_setup_receipt.json)):

   > ```text
   > <SOFTWARE>/node_modules/@sqlite.org/sqlite-wasm/dist/index.mjs
   > <SOFTWARE>/node_modules/@sqlite.org/sqlite-wasm/dist/sqlite3.wasm
   > ```

   Notice the effects of:

   - The listed paths must belong to this reviewed checkout.
   - A file listing checks presence. The locked installation and the generator’s checks supply further evidence about the files being used.

<a name="require-search"></a>

7. Require search to be available when generating the next site.

   Invoke this:

   ```sh
   export GUAVAJAM_REQUIRE_SEARCH=1
   ```

   Expect exit code `0` with no stdout or stderr ([recorded setup](https://github.com/nashspence/guavajam/blob/bbc74312a7bc0a6d64f3d2e3d25d342c27f3f6d1/review/documentation/search_setup_receipt.json)):

   > *[No terminal output.]*

   Notice the effects of:

   - `1` makes missing required runtime files an error during generation.
   - This step sets a requirement; it does not rebuild an existing site.

<a name="ready"></a>

## Build and try the search

<a name="continue"></a>

Keep this shell open. Once you have the publication and trust inputs described at the [start of Read and discover works](guide-read.md#start), continue at its [site-generation step](guide-read.md#site-example). Generate a new site with these settings, serve it through HTTP as that workflow describes, then try a search and a metadata filter. The generator copies the selected runtime into the generated site; readers do not need your local Node installation. The [search contract](contract-search.md) explains the scopes and literal metadata fields.

<a name="return"></a>

The downloaded files stay in the setup after the shell closes. The two exported settings do not. After [returning to your tools](guide-resume.md), repeat the [runtime selection and file check](#select-runtime) before building another searchable site. If you selected different software or removed its package directory, repeat the installation from the beginning. The [configuration contract](contract-configuration.md) records the generator’s settings, and the [site command](reference-generator-site.md) describes generation.
