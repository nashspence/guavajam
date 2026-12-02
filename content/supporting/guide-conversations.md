---
title: "From conversations to reviewed source"
abstract: "Keep private capture, branch selection, review and publication as separate acts with explicit custody."
metadata:
  Kind: Guide
  Topic: ["Conversation","Source","Preservation"]
  Component: ["a-chatgpt-conversation-archiver-browser-extension","a-chatgpt-conversation-archive-gfm-extractor"]
---

<a name="metadata"></a>

<a name="capture"></a>

## Capture privately

<a name="capture-detail"></a>

The browser extension captures the native branching conversation from the current supported ChatGPT page. It preserves the returned graph and separately audits selected-branch evidence; it does not reconstruct everything that might ever have been visible. Save the downloaded ZIP privately. See [Native conversation capture](contract-capture.md).

<a name="select"></a>

## Select a branch for review

<a name="list"></a>

```sh
a-chatgpt-conversation-archive-gfm-extractor ../private/conversation.zip --list
```

<a name="extract"></a>

```sh
a-chatgpt-conversation-archive-gfm-extractor ../private/conversation.zip --conversation "$ID" \
  --tip "$NODE" --output ../private/review.md
```

<a name="review"></a>

Select an exact conversation ID and optionally a mapping node in place of the recorded current node. The output must be a new private Markdown file outside Git worktrees. The optional metadata input is a local YAML literal mapping. See [Extraction contract](contract-extract.md) and [Extractor command](reference-extractor.md).

<a name="publish"></a>

## Review before disclosure

<a name="publish-detail"></a>

Review visible text, attribution, omissions, links, identities and any embedded sensitive material. Copy only reviewed, appropriate supporting source into the work. A source record can attribute an utterance without establishing its truth. Keep native private JSON and archives outside tracked publication source. Follow [Composing a work](guide-compose.md) and [Publishing and verifying editions](guide-publish.md).
