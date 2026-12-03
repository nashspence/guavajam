---
title: "Read and discover works"
abstract: "Turn a verified local history into a reader, then understand discovery across works and private preview boundaries."
metadata:
  type: guided workflow
  component: "a-guavajam-static-website-generator"
  basis: authored
---

<a name="metadata"></a>

<a name="start"></a>

Make a reading site from a publication you have already checked. Start with the local source copy, external signer policy and retained catalog from [Follow a publication](guide-publish.md). You will finish with a generated site and know how to find its source documents and passages. The site presents the accepted history; it does not choose a new publisher for you.

<a name="setup"></a>

Begin with the website generator installed through [Add an optional tool](guide-tools.md). For the interactive filters used below, complete [Prepare browser search](guide-search.md), then return to the site-generation step below. If you already prepared search in this shell, keep its settings and continue. You need the complete local Git history and access to any referenced public assets. Supply the absolute paths of your source copy, external signer policy and retained catalog. For the *ref*, the name selecting a Git history, use `refs/remotes/origin/guavajam` from the reader workflow, or deliberately choose the actual complete local publication history. The commands create a new output directory outside the source repository.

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

After a successful run, keep the `SITE` path and open the site using the next step. The generator checks the selected history against your retained catalog, then builds the reading view. A new output directory alone cannot tell it what you previously accepted. Building the source view does not check delivery of external files. A single exact revision uses [render](reference-generator-render.md); [site](reference-generator-site.md) generates work history, while [update](reference-generator-update.md) manages successive verified generations and caches. These are native references, not alternative authorities. The [reader representation contract](contract-views.md) explains the citation and source routes.

<a name="serve"></a>

## Open the site in your browser

<a name="serve-purpose"></a>

A *web server* sends files to your browser over HTTP. With the search runtime included by the preparation step, Python's [local server](https://docs.python.org/3.12/library/http.server.html#command-line-interface) lets the browser load the site's search data and code. The address `127.0.0.1` reaches only your own computer; `--directory` selects the generated site. Run this in the shell where `SITE` is still set.

<a name="serve-command"></a>

```sh
python -m http.server --bind 127.0.0.1 --directory "$SITE" 8000
```

<a name="serve-result"></a>

Keep that command running and open `http://127.0.0.1:8000/` in your browser. Follow a document link, then try its search. The terminal shows requests as you browse. If port 8000 is already in use, choose another available port and use that same number in the browser address. Press Ctrl+C in the terminal when you finish. Opening the HTML file directly remains useful for ordinary links and reading, but does not establish a working search session.

<a name="collections"></a>

## Discover several works

<a name="index-detail"></a>

For a collection, list public repository URLs in index.yaml and independently configured per-repository signer policies in trust.yaml. The index is a directory, not publisher authority. Use [native index initialization](reference-generator-init.md) to create an optional administrative repository or [index](reference-generator-index.md) with those existing files and a managed output. Follow [Collections and feeds](contract-index.md) for exact formats and retained checkpoints; [Deployment](contract-deployment.md) for optional service and Pages contexts.

<a name="search"></a>

## Find a passage

<a name="search-detail"></a>

Choose the scope that fits your question: works, editions, documents or passages. For this software documentation, use the document `type` field to find a `guided workflow` or a `contract element`. The `component` field identifies the responsible software; `basis` distinguishes `authored` text from `generated` declarations. Open the matching document and follow its passage links. These fields help you find the evidence; they do not verify its truth. [Discovery and search](contract-search.md) explains how the search records are derived.

<a name="preview"></a>

## Review without publication

<a name="preview-detail"></a>

For a private committed draft rather than accepted history, use [native preview](reference-generator-preview.md) with the explicit local ref and a new destination; [Docker preview](reference-generator-preview-docker.md) requires a reviewed digest-pinned image. Private assets require separately scoped read-only storage and isolated authenticated access. Preview remains a draft view. When you finish, retain the catalog beside the source and use it for later updates. This site example explains the workflow; it is not a newly recorded browser or hosting-provider session.
