---
title: "Website generation and search"
abstract: "A generated site for two local editions and a recorded passage search."
metadata:
  type: workflow
  component: "a-guavajam-static-website-generator"
  basis: authored
  architecture: "x86-64"
  browser: "firefox 157.0"
  os: "ubuntu 24.04"
  shell: "dash"
---

<a name="metadata"></a>

<a name="start"></a>

I used a coding agent to generate a reading site for the two editions from [Checking a publication](guide-publish.md). The exercise used its local source copy, external signer policy and retained catalog.

<a name="setup"></a>

I used the local publication exercise’s `WORK`, `SIGNERS`, `CATALOG` and ref, `refs/remotes/origin/guavajam`. Its command environment was Ubuntu 24.04 with dash; the independently recorded browser was Firefox 157.0. This was separate from the minimal installation container. The [receipt](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json) retains command groups and browser observations. [Optional tools](guide-tools.md) and [Browser search setup](guide-search.md) describe their own setup recordings.

<a name="site-example"></a>

1. I generated the site from the reader copy and retained catalog.

   ```sh
   printf '%s' 'Local source repository: ' >&2
   IFS= read -r WORK
   printf '%s' 'External allowed-signers file: ' >&2
   IFS= read -r SIGNERS
   printf '%s' 'Local publication ref: ' >&2
   IFS= read -r REF
   printf '%s' 'Retained catalog file: ' >&2
   IFS= read -r CATALOG
   SITE=$(mktemp -d)/site
   a-guavajam-static-website-generator site --repo "$WORK" --ref "$REF" \
     --output "$SITE" --ssh-allowed-signers "$SIGNERS" --previous-catalog "$CATALOG"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   Standard output excerpt:

   > ```text
   > Wrote 2 edition(s).
   > ```

   Standard error excerpt:

   > ```text
   > Local source repository: External allowed-signers file: Local publication ref: Retained catalog file:
   > ```

<a name="site-detail"></a>

The site contained two editions. The generator checked history against the retained catalog and built the reading view. The [site command](reference-generator-site.md), [Reader representation](contract-views.md), [render](reference-generator-render.md) and [update](reference-generator-update.md) describe the interfaces.

<a name="serve"></a>

## Local reading session

<a name="serve-purpose"></a>

A *web server* sends files to a browser over HTTP. The exercise used Python's [local server](https://docs.python.org/3.12/library/http.server.html#command-line-interface) and `127.0.0.1`, an address local to the computer. `--directory` selected the generated site.

<a name="serve-command"></a>

1. I served the generated site locally for the browser session. The response below is the completed server session, including its interruption.

   ```sh
   python -m http.server --bind 127.0.0.1 --directory "$SITE" 8000
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json)).

   Standard output excerpt:

   > ```text
   > Serving HTTP on 127.0.0.1 port 8000 (http://127.0.0.1:8000/) ...
   >
   > Keyboard interrupt received, exiting.
   > ```

   Standard error excerpt:

   > ```text
   > 127.0.0.1 - - [05/Dec/2026 02:01:19] "GET / HTTP/1.1" 200 -
   > 127.0.0.1 - - [05/Dec/2026 02:01:21] "GET / HTTP/1.1" 200 -
   > 127.0.0.1 - - [05/Dec/2026 02:01:21] "GET /search.js HTTP/1.1" 200 -
   > 127.0.0.1 - - [05/Dec/2026 02:01:21] "GET /search-state.js HTTP/1.1" 200 -
   > 127.0.0.1 - - [05/Dec/2026 02:01:21] "GET /search-prefetch.js HTTP/1.1" 200 -
   > 127.0.0.1 - - [05/Dec/2026 02:01:21] "GET /search-limits.js HTTP/1.1" 200 -
   > 127.0.0.1 - - [05/Dec/2026 02:01:21] "GET /versions.e80e1ae672b7f5c96b30df43e0dc7fbff16f01e0bd9d0e7aa8d39309cc6f130b.sqlite.gz HTTP/1.1" 200 -
   > 127.0.0.1 - - [05/Dec/2026 02:01:21] "GET /editions/57a13b9931941dc02c3ee6e4f381082726c3fcd0/read/index.html HTTP/1.1" 200 -
   > 127.0.0.1 - - [05/Dec/2026 02:01:21] "GET /search-prefetch.js HTTP/1.1" 304 -
   > ...
   > 127.0.0.1 - - [05/Dec/2026 02:01:23] "GET /search-prefetch.js HTTP/1.1" 304 -
   > 127.0.0.1 - - [05/Dec/2026 02:01:23] "GET /search-hash.js HTTP/1.1" 200 -
   > 127.0.0.1 - - [05/Dec/2026 02:01:23] "GET /sqlite3.wasm HTTP/1.1" 200 -
   > 127.0.0.1 - - [05/Dec/2026 02:01:23] "GET /editions/57a13b9931941dc02c3ee6e4f381082726c3fcd0/read/index.html HTTP/1.1" 304 -
   > ```

<a name="serve-result"></a>

3. The agent opened `http://127.0.0.1:8000/` in Firefox and selected the two edition links. ([browser record](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/browser/receipt.json))

   > *[Two editions appeared in the history. The later edition contained “The tide was low.” and “The observation was made from the shore.” The earlier edition contained only the first sentence.]*

<a name="collections"></a>

## Collection formats

<a name="index-detail"></a>

The exercise contained one work. [Collections and feeds](contract-index.md), [index initialization](reference-generator-init.md), [index](reference-generator-index.md) and [Deployment](contract-deployment.md) describe collections and hosted sites.

<a name="search"></a>

## Passage search

<a name="search-detail"></a>

4. The agent returned to the later edition and searched for `shore`. ([browser record](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/browser/receipt.json))

   > *[The search found the passage. Opening the result selected the later edition's `observation` anchor. The required search runtime loaded without page errors.]*

   [Discovery and search](contract-search.md) describes search scopes and metadata fields.

<a name="preview"></a>

## End of session

<a name="preview-detail"></a>

5. The agent interrupted the server with SIGINT, the signal sent by Ctrl+C. Its recorded completion and output are shown in the server entry. The catalog was retained with the source copy. [Native preview](reference-generator-preview.md) and [Docker preview](reference-generator-preview-docker.md) describe unpublished draft views.
