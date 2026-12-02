---
title: "a-chatgpt-conversation-archive-gfm-extractor"
abstract: "Select a native private conversation branch and produce review GFM."
metadata:
  Kind: Contract
  Topic: ["Conversation","Source"]
  Component: "a-chatgpt-conversation-archive-gfm-extractor"
---

<a name="metadata"></a>

<a name="usage"></a>

```text
a-chatgpt-conversation-archive-gfm-extractor SOURCE (--list | --conversation ID) [--tip NODE] [--output FILE] [--metadata FILE]
```

<a name="arguments"></a>

SOURCE is a private ZIP or conversations JSON file. --list is exclusive of tip, output and metadata. --conversation requires output and permits tip and metadata. The output is a new private .md file outside Git worktrees.
