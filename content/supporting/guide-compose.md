---
title: "Composing a work"
abstract: "Create a publication repository, write a manuscript, organize supporting material and validate a private draft."
metadata:
  Kind: Guide
  Topic: ["Source","Setup","Publication"]
  Component: "guavajam"
---

<a name="metadata"></a>

<a name="start"></a>

## Start with source

<a name="initial"></a>

A work has one publication history on `refs/heads/guavajam`. An administrative or software history can remain separate. Initialize once; subsequent editing uses ordinary Git. Installation and exact tool selection are described in [Software and releases](guide-software.md).

<a name="setup"></a>

Prepare an owner-only environment file outside the work with `GUAVAJAM_TITLE`, `GUAVAJAM_AUTHOR` and optional language and rights. For remote initialization also select `GUAVAJAM_REPO` and a full reviewed `GUAVAJAM_TOOL_REF`. Supply independent signer material only when needed.

<a name="new-work"></a>

```sh
guavajam init work --env ../work.env --output ../new-work --local
```

<a name="attach"></a>

To attach to existing software without rewriting its history:

<a name="attach-example"></a>

```sh
guavajam init work --env ../work.env --attach . --output ../work-draft
```

<a name="draft"></a>

Both forms leave a draft, not an accepted edition. Review administrative workflows before granting their authority. For exact choices see [initializer](reference-command-init.md#usage); for templates see [resource export](reference-command-resources.md#usage).

<a name="composition"></a>

## Compose the source

<a name="manuscript"></a>

The manuscript explains the work and gives meaningful links to supporting material. Put title, authorship, language, rights and bibliographic declarations in its front matter. Do not repeat them as body headings. See [Work source](contract-work-source.md).

<a name="support"></a>

Supporting documents are independently readable. Give each a specific title and abstract; use literal metadata to describe useful categories, rather than encoding an artificial hierarchy. Use flat stable filenames and explicit passage anchors. See [Supporting documents](contract-supporting.md).

<a name="dependencies"></a>

Keep passive supplements inside the committed work where appropriate. Managed images and media require explicit asset policy and verified identities; see [Media and supplements](contract-media.md) and [Managing assets](guide-assets.md). Never put native private conversation archives, credentials or private signing keys in the publication tree.

<a name="validate"></a>

## Check a private draft

<a name="validate-example"></a>

```sh
git add content
guavajam validate-sources
```

<a name="validation"></a>

The source check examines tracked source and local references, not the trustworthiness or truth of the text. Invalid source fails rather than becoming a partially accepted publication. Commit the reviewed draft before exact-revision qualification. See [Source validation](reference-command-validate-sources.md), [Publishing and verifying editions](guide-publish.md), and [Native source declarations](reference-source-contract.md).
