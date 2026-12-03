---
title: "From conversations to reviewed source"
abstract: "Capture a native private conversation, choose a branch for review, and incorporate only reviewed material in a work."
metadata:
  Component: ["a-chatgpt-conversation-archiver-browser-extension","a-chatgpt-conversation-archive-gfm-extractor"]
  Basis: Authored
---

<a name="metadata"></a>

<a name="capture"></a>

A conversation can contain alternative responses, private context and omitted material. Preserve the native record before choosing what belongs in a public work. Use the independently built browser archiver at the reviewed software version ([Software and releases](guide-software.md)); it requires supported Chrome and access to the actual supported ChatGPT conversation tab. The [native distribution reference](reference-distributions.md) declares the browser version and permissions. Capture using the extension, save the downloaded ZIP in private storage and keep the original outside Git. The [capture contract](contract-capture.md) explains the native graph and audit limitations.

<a name="select"></a>

## Choose what to review

<a name="environment"></a>

[Install and check the extractor](guide-software.md#install-extractor) in the reviewed tool shell. Stay in that shell; Git and pinned Pandoc must remain available. This Bash session starts with your private archive and an existing review directory outside all Git worktrees. Supply their absolute paths; the output filename below must not already exist.

<a name="list"></a>

```sh
read -r -p 'Private archive path: ' ARCHIVE
read -r -p 'Private review directory: ' REVIEW
a-chatgpt-conversation-archive-gfm-extractor "$ARCHIVE" --list
```

<a name="selection"></a>

The command lists conversation IDs and titles locally. Select the exact ID for the conversation you intend to review. By default extraction follows its recorded current_node, not all alternatives. For another branch, independently inspect the native graph to identify the exact node and add --tip as described in the [native extractor reference](reference-extractor.md#prerequisites).

<a name="extract"></a>

```sh
read -r -p 'Exact conversation ID: ' ID
a-chatgpt-conversation-archive-gfm-extractor "$ARCHIVE" --conversation "$ID" \
  --output "$REVIEW/review.md"
```

<a name="review"></a>

The output is a new private review file and diagnostics, not a publication. Review it against the original graph, including attribution, omissions, links and sensitive material; see [Extraction contract](contract-extract.md). The selected native graph cannot establish the truth of an utterance or reveal every event the server did not return.

<a name="publish"></a>

## Incorporate reviewed source

<a name="publish-detail"></a>

Only after deliberate review and redaction, copy appropriate supporting GFM into the work under a stable slug, link it from the manuscript, and validate the work. The [first-work guide](guide-compose.md) explains the source and acceptance steps; [Following a publication](guide-publish.md) explains independent verification. Keep the native archive and credentials outside the published source. These commands describe the selected workflow, not a newly captured or executed live conversation.
