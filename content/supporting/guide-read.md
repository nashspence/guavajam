---
title: "Website generation and search"
abstract: "Build a site for the example publication, read its two editions and find a passage through browser search."
metadata:
  type: guided workflow
  component: "a-guavajam-static-website-generator"
  basis: authored
  os: ubuntu 24.04
  architecture: x86-64
  shell: bash
  browser: firefox 157.0
---

<a name="metadata"></a>

<a name="start"></a>

Make a reading site for the two editions from [Checking a publication](guide-publish.md). Use its local source copy, external signer policy and retained catalog. You will read both editions and search for a passage in the later one.

<a name="setup"></a>

Install the generator through [Optional tools](guide-tools.md) and complete [Browser search setup](guide-search.md). Keep that shell open with its search settings. Supply the reader workflow's `WORK`, `SIGNERS` and `CATALOG` paths when prompted. For the *ref*, the name selecting a Git history, enter `refs/remotes/origin/guavajam`. The [workflow record](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/publication/receipt.json) includes the commands and browser actions below.

<a name="site-example"></a>

```sh
read -r -p 'Local source repository: ' WORK
read -r -p 'External allowed-signers file: ' SIGNERS
read -r -p 'Local publication ref: ' REF
read -r -p 'Retained catalog file: ' CATALOG
SITE=$(mktemp -d)/site
a-guavajam-static-website-generator site --repo "$WORK" --ref "$REF" \
  --output "$SITE" --ssh-allowed-signers "$SIGNERS" --previous-catalog "$CATALOG"
```

<a name="site-detail"></a>

The recorded command returned exit code `0` and printed `Wrote 2 edition(s).` Keep the `SITE` path. The generator checks the history against your retained catalog, then builds the reading view. The [site command](reference-generator-site.md) describes this operation; [Reader representation](contract-views.md) explains its source and citation links. [Render](reference-generator-render.md) and [update](reference-generator-update.md) describe related interfaces.

<a name="serve"></a>

## Open the site in your browser

<a name="serve-purpose"></a>

A *web server* sends files to your browser over HTTP. With the search runtime included by the preparation step, Python's [local server](https://docs.python.org/3.12/library/http.server.html#command-line-interface) lets the browser load the site's search data and code. The address `127.0.0.1` reaches only your own computer; `--directory` selects the generated site. Run this in the shell where `SITE` is still set.

<a name="serve-command"></a>

```sh
python -m http.server --bind 127.0.0.1 --directory "$SITE" 8000
```

<a name="serve-result"></a>

Keep the server running and open `http://127.0.0.1:8000/` in the browser named in this workflow's metadata. The history lists two editions. Open the later edition: it contains both “The tide was low.” and “The observation was made from the shore.” Open the earlier edition and check that the second sentence is absent. The terminal shows the browser's requests. If port 8000 is occupied, stop and free it before continuing this recorded path.

<a name="collections"></a>

## Related collection formats

<a name="index-detail"></a>

This example contains one work. [Collections and feeds](contract-index.md), [index initialization](reference-generator-init.md), [index](reference-generator-index.md) and [Deployment](contract-deployment.md) describe the separate interfaces for collections and hosted sites.

<a name="search"></a>

## Find a passage

<a name="search-detail"></a>

Return to the later edition, open its passage search and search for `shore`. The recorded search found one passage. Open the result and check that it leads to the sentence in that exact edition. [Discovery and search](contract-search.md) explains the search scopes and metadata filters. This small example has only its manuscript; the software documentation's document types and compatibility fields belong to its own source.

<a name="preview"></a>

## Finish the session

<a name="preview-detail"></a>

Press Ctrl+C in the terminal running the server. The recorded server printed `Keyboard interrupt received, exiting.` and returned exit code `0`. Keep the catalog with the source copy for later checks. [Native preview](reference-generator-preview.md) and [Docker preview](reference-generator-preview-docker.md) describe the separate interfaces for unpublished drafts.
