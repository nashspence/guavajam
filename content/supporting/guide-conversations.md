---
title: "Turn a conversation into reviewed source"
abstract: "Capture a native private conversation, choose a branch for review, and incorporate only reviewed material in a work."
metadata:
  type: guided workflow
  component: ["a-chatgpt-conversation-archiver-browser-extension","a-chatgpt-conversation-archive-gfm-extractor"]
  basis: authored
---

<a name="metadata"></a>

<a name="capture"></a>

Prepare a private conversation for careful review before using any of it in a public work. A conversation may contain alternate responses, sensitive context and gaps. You will retain the original archive, choose one path through the conversation and create a separate review file. The original record remains private while you decide what, if anything, to publish.

<a name="capture-inputs"></a>

Start with supported Chrome, access to the supported ChatGPT conversation tab, and the independently built browser archiver at the [reviewed software revision](guide-software.md). The [distribution declarations](reference-distributions.md) state its browser version and permissions. Capture with the extension, save the downloaded ZIP in private storage and keep the original outside Git. The [capture contract](contract-capture.md) explains what the record can include and what it cannot establish.

<a name="select"></a>

## Choose what to review

<a name="environment"></a>

[Add and check the optional tool](guide-tools.md), beginning with its directory-change step and choosing the conversation extractor. Stay in that tool shell. Start with your private archive and an existing private review directory outside all Git checkouts. Supply their absolute paths. The new review filename below must not already exist.

<a name="list"></a>

```sh
read -r -p 'Private archive path: ' ARCHIVE
read -r -p 'Private review directory: ' REVIEW
a-chatgpt-conversation-archive-gfm-extractor "$ARCHIVE" --list
```

<a name="selection"></a>

Read the listed conversation IDs and titles, then select the exact ID you intend to review. The archive is a *graph*, a record of messages and their connections, so it may hold several paths through one conversation. By default the extractor follows the recorded `current_node`. To select another path, inspect the original graph, identify the final message you intend to use and supply `--tip` as described in the [extractor command](reference-extractor.md#usage).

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

After reviewing and removing material that should stay private, copy only the text you chose into the work. If it belongs in a supporting document, give it a stable filename, link it from the manuscript and validate the work. *GFM* means GitHub Flavored Markdown, the text format used for this review output. The [first-work guide](guide-compose.md) explains the source and acceptance steps; [Following a publication](guide-publish.md) explains independent verification. Keep the native archive and credentials outside the published source. You now have the original private record, a separate review file and a deliberate decision about any material carried into the work. These commands describe the workflow; they do not claim a newly recorded session with your conversation.
