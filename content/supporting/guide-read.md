---
title: "Reading and discovering works"
abstract: "Turn a verified local history into a reader, then understand discovery across works and private preview boundaries."
metadata:
  Component: "a-guavajam-static-website-generator"
  Basis: Authored
---

<a name="metadata"></a>

<a name="start"></a>

A reader should be able to move from a repository to a readable work without granting the presentation system publication authority. If you have completed [Following a publication](guide-publish.md), you already have a source mirror, external signer policy and retained catalog. Otherwise obtain those independently before building a view.

<a name="setup"></a>

[Install and check the optional generator](guide-software.md#install-generator) in the reviewed tool shell. Stay in that shell while running the commands below. It needs the pinned toolchain and complete Git objects. Building the source view does not verify asset delivery; readers need access to referenced public assets. Use a new output directory outside the source repository. This example establishes its own work and trust paths; provide the absolute paths of your complete local reader repository, external signer policy, and independently retained catalog when prompted. Use the ref refs/remotes/origin/guavajam from the reader guide, or deliberately select the actual complete local publication history. If you have not yet retained a catalog, establish your first observation in the reader guide before proceeding.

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

The generator verifies selected history and derives a site directory. The retained catalog supplies the continuity baseline; a new site alone cannot know what you previously accepted. Open the generated index.html for static navigation. A single exact revision uses [render](reference-generator-render.md); [site](reference-generator-site.md) generates work history, while [update](reference-generator-update.md) manages successive verified generations and caches. These are native references, not alternative authorities. The [reader representation contract](contract-views.md) explains the citation and source routes.

<a name="collections"></a>

## Discover several works

<a name="index-detail"></a>

For a collection, list public repository URLs in index.yaml and independently configured per-repository signer policies in trust.yaml. The index is a directory, not publisher authority. Use [native index initialization](reference-generator-init.md) to create an optional administrative repository or [index](reference-generator-index.md) with those existing files and a managed output. Follow [Collections and feeds](contract-index.md) for exact formats and retained checkpoints; [Deployment](contract-deployment.md) for optional service and Pages contexts.

<a name="search"></a>

## Find a passage

<a name="search-detail"></a>

Choose the appropriate scope: works, editions, documents or passages. The titles and abstracts describe the documents; Component identifies the responsible implementation and Basis distinguishes generated reference from authored explanation in this documentation. Metadata and search help find evidence, not verify its truth. [Discovery and search](contract-search.md) explains the derived representation.

<a name="preview"></a>

## Review without publication

<a name="preview-detail"></a>

For a private committed draft rather than accepted history, use [native preview](reference-generator-preview.md) with the explicit local ref and a new destination; [Docker preview](reference-generator-preview-docker.md) requires a reviewed digest-pinned image. Private assets require separately scoped read-only storage and isolated authenticated access. Preview remains provisional. This guide's site example is illustrative; it is not a fresh browser or provider qualification.
