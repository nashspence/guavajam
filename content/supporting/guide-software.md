---
title: "Software and releases"
abstract: "Choose the appropriate distribution and locate the documentation and verification evidence for an exact software revision."
metadata:
  Kind: Guide
  Topic: ["Software","Setup"]
  Component: ["guavajam","a-guavajam-static-website-generator","a-chatgpt-conversation-archiver-browser-extension","a-chatgpt-conversation-archive-gfm-extractor"]
---

<a name="metadata"></a>

<a name="choose"></a>

## Choose the software

<a name="components"></a>

GuavaJam owns the source and publication contracts. The optional generator owns derived views. The browser archiver is independently distributable; the extractor consumes the source contract and transforms private data. None of these roles transfers authority over unrelated state. See [Software distributions](reference-distributions.md#versions).

<a name="install"></a>

For development, use the repository's pinned mise/uv environment. For installation from Git, select an exact reviewed software commit for the core and any optional Python consumers; do not treat an arbitrary branch or package version as exact provenance.

<a name="install-example"></a>

```sh
uvx --from "git+https://github.com/nashspence/guavajam.git@$CODE" guavajam --help
```

<a name="archiver"></a>

The browser extension is separately built from its native package and manifest. See [Native capture](contract-capture.md).

<a name="versions"></a>

## Identify the relevant version

<a name="applicability"></a>

A software version identifies a distribution; a schema identifier identifies a format; an edition commit identifies this work's source. They are different identities. Find the declared coordinated version in [Software distributions](reference-distributions.md#versions). For an issued release, retain its artifact evidence and follow its exact documentation edition rather than assuming the latest work applies. See [Release evidence](contract-release.md).

<a name="operation"></a>

## Find the exact operational interface

<a name="operation-links"></a>

- [Configuration and command recipes](contract-configuration.md)
- [Release evidence and compatibility](contract-release.md)
- [Source tools](guide-compose.md)
- [Publication tools](guide-publish.md)
- [Asset tools](guide-assets.md)
- [Optional website tools](guide-read.md)
- [Archive tools](guide-preserve.md)
- [Conversation tools](guide-conversations.md)
