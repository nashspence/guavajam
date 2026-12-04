---
title: "Website generation and search"
abstract: "A generated site for two local editions and a recorded passage search."
metadata:
  type: workflow
  component: "a-guavajam-static-website-generator"
  basis: authored
  os: ubuntu 24.04
  architecture: x86-64
  shell: bash
  browser: firefox 157.0
---

<a name="metadata"></a>

<a name="start"></a>

I used a coding agent to generate a reading site for the two editions from [Checking a publication](guide-publish.md). The exercise used its local source copy, external signer policy and retained catalog.

<a name="setup"></a>

The generator and search settings are described in [Optional tools](guide-tools.md) and [Browser search setup](guide-search.md). The exercise supplied `WORK`, `SIGNERS`, `CATALOG` and the *ref*, the name selecting a Git history: `refs/remotes/origin/guavajam`. The [record](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/publication/receipt.json) contains the command groups and browser observations.

<a name="site-example"></a>

1. I generated the site from the reader copy and retained catalog.

   Command:

   ```bash
   read -r -p 'Local source repository: ' WORK
   read -r -p 'External allowed-signers file: ' SIGNERS
   read -r -p 'Local publication ref: ' REF
   read -r -p 'Retained catalog file: ' CATALOG
   SITE=$(mktemp -d)/site
   a-guavajam-static-website-generator site --repo "$WORK" --ref "$REF" \
     --output "$SITE" --ssh-allowed-signers "$SIGNERS" --previous-catalog "$CATALOG"
   ```

   Observed exit code `0` ([recorded run](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/publication/receipt.json)):

   Standard output:

   > ```text
   > Wrote 2 edition(s).
   > ```

<a name="site-detail"></a>

The site contained two editions. The generator checked history against the retained catalog and built the reading view. The [site command](reference-generator-site.md), [Reader representation](contract-views.md), [render](reference-generator-render.md) and [update](reference-generator-update.md) describe the interfaces.

<a name="serve"></a>

## Local reading session

<a name="serve-purpose"></a>

A *web server* sends files to a browser over HTTP. The exercise used Python's [local server](https://docs.python.org/3.12/library/http.server.html#command-line-interface) and `127.0.0.1`, an address local to the computer. `--directory` selected the generated site.

<a name="serve-command"></a>

2. I served the generated site locally for the browser session. The response below is the completed server session, including its interruption.

   Command:

   ```bash
   python -m http.server --bind 127.0.0.1 --directory "$SITE" 8000
   ```

   Observed exit code `0` ([recorded run](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/publication/receipt.json)):

   Standard output:

   > ```text
   > Serving HTTP on 127.0.0.1 port 8000 (http://127.0.0.1:8000/) ...
   >
   > Keyboard interrupt received, exiting.
   > ```

   Standard error:

   > ```text
   > 127.0.0.1 - - [04/Dec/2026 05:43:43] "GET / HTTP/1.1" 200 -
   > 127.0.0.1 - - [04/Dec/2026 05:43:44] "GET / HTTP/1.1" 200 -
   > 127.0.0.1 - - [04/Dec/2026 05:43:45] "GET /search.js HTTP/1.1" 200 -
   > 127.0.0.1 - - [04/Dec/2026 05:43:45] "GET /search-state.js HTTP/1.1" 200 -
   > 127.0.0.1 - - [04/Dec/2026 05:43:45] "GET /search-prefetch.js HTTP/1.1" 200 -
   > 127.0.0.1 - - [04/Dec/2026 05:43:45] "GET /search-limits.js HTTP/1.1" 200 -
   > 127.0.0.1 - - [04/Dec/2026 05:43:45] "GET /versions.f92ca5aec9bc42d84afb56a8189ba71c2990592cd4f63059b03d4361ab82bbb0.sqlite.gz HTTP/1.1" 200 -
   > 127.0.0.1 - - [04/Dec/2026 05:43:45] "GET /editions/574ebff17b58e34819fffe9f7158d56be6b9b578/read/index.html HTTP/1.1" 200 -
   > 127.0.0.1 - - [04/Dec/2026 05:43:45] "GET /search-prefetch.js HTTP/1.1" 304 -
   > 127.0.0.1 - - [04/Dec/2026 05:43:45] "GET /search-limits.js HTTP/1.1" 304 -
   > 127.0.0.1 - - [04/Dec/2026 05:43:45] "GET /editions/bb76dccfb1bc65a7ea89330a4b00cebb91f1562f/read/index.html HTTP/1.1" 200 -
   > 127.0.0.1 - - [04/Dec/2026 05:43:45] "GET /search-prefetch.js HTTP/1.1" 304 -
   > 127.0.0.1 - - [04/Dec/2026 05:43:45] "GET /search-limits.js HTTP/1.1" 304 -
   > 127.0.0.1 - - [04/Dec/2026 05:43:45] "GET /editions/574ebff17b58e34819fffe9f7158d56be6b9b578/read/index.html HTTP/1.1" 304 -
   > 127.0.0.1 - - [04/Dec/2026 05:43:46] "GET /editions/574ebff17b58e34819fffe9f7158d56be6b9b578/read/search.html HTTP/1.1" 200 -
   > 127.0.0.1 - - [04/Dec/2026 05:43:46] "GET /search.js HTTP/1.1" 304 -
   > 127.0.0.1 - - [04/Dec/2026 05:43:46] "GET /search-state.js HTTP/1.1" 304 -
   > 127.0.0.1 - - [04/Dec/2026 05:43:46] "GET /search-prefetch.js HTTP/1.1" 304 -
   > 127.0.0.1 - - [04/Dec/2026 05:43:46] "GET /search-limits.js HTTP/1.1" 304 -
   > 127.0.0.1 - - [04/Dec/2026 05:43:46] "GET /editions/574ebff17b58e34819fffe9f7158d56be6b9b578/search/passages.d197d9c439ef9d0776b6399edb3d4a6afefd3ab85d03c5217e92b82871c0d977.sqlite.gz HTTP/1.1" 200 -
   > 127.0.0.1 - - [04/Dec/2026 05:43:46] "GET /search-worker.js HTTP/1.1" 200 -
   > 127.0.0.1 - - [04/Dec/2026 05:43:46] "GET /sqlite3.mjs HTTP/1.1" 200 -
   > 127.0.0.1 - - [04/Dec/2026 05:43:46] "GET /search-limits.js HTTP/1.1" 304 -
   > 127.0.0.1 - - [04/Dec/2026 05:43:46] "GET /search-download.js HTTP/1.1" 200 -
   > 127.0.0.1 - - [04/Dec/2026 05:43:46] "GET /search-prefetch.js HTTP/1.1" 304 -
   > 127.0.0.1 - - [04/Dec/2026 05:43:46] "GET /search-hash.js HTTP/1.1" 200 -
   > 127.0.0.1 - - [04/Dec/2026 05:43:46] "GET /sqlite3.wasm HTTP/1.1" 200 -
   > 127.0.0.1 - - [04/Dec/2026 05:43:46] "GET /editions/574ebff17b58e34819fffe9f7158d56be6b9b578/read/index.html HTTP/1.1" 304 -
   > ```

<a name="serve-result"></a>

3. The agent opened `http://127.0.0.1:8000/` in Firefox and selected the two edition links. ([browser record](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/publication/browser/receipt.json))

   > *[Two editions appeared in the history. The later edition contained “The tide was low.” and “The observation was made from the shore.” The earlier edition contained only the first sentence.]*

<a name="collections"></a>

## Collection formats

<a name="index-detail"></a>

The exercise contained one work. [Collections and feeds](contract-index.md), [index initialization](reference-generator-init.md), [index](reference-generator-index.md) and [Deployment](contract-deployment.md) describe collections and hosted sites.

<a name="search"></a>

## Passage search

<a name="search-detail"></a>

4. The agent returned to the later edition and searched for `shore`. ([browser record](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/publication/browser/receipt.json))

   > *[The search found the passage. Opening the result selected the later edition's `observation` anchor. The required search runtime loaded without page errors.]*

   [Discovery and search](contract-search.md) describes search scopes and metadata fields.

<a name="preview"></a>

## End of session

<a name="preview-detail"></a>

5. The agent interrupted the server with SIGINT, the signal sent by Ctrl+C. Its recorded completion and output are shown in the server entry. The catalog was retained with the source copy. [Native preview](reference-generator-preview.md) and [Docker preview](reference-generator-preview-docker.md) describe unpublished draft views.
