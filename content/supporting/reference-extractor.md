---
title: a-chatgpt-conversation-archive-gfm-extractor
abstract: Convert one selected ChatGPT export branch to private GFM for review and redaction.
metadata:
  type: contract element
  component: a-chatgpt-conversation-archive-gfm-extractor
  version: 0.1.0
  basis: generated
---

<a name="metadata"></a>

<a name="usage"></a>

```text
usage: a-chatgpt-conversation-archive-gfm-extractor [-h]
                                                    (--list | --conversation CONVERSATION)
                                                    [--tip TIP] [--output OUTPUT]
                                                    [--metadata METADATA]
                                                    source
```

<a name="arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `source` | private native capture/export ZIP or conversations JSON file | Required | — | — |
| `--list` | print IDs and titles locally as JSON lines | See alternatives | no | — |
| `--conversation` | exact conversation ID | See alternatives | — | — |
| `--tip` | mapping node to use in place of current_node | Optional | — | — |
| `--output` | new review GFM .md file outside Git worktrees | Optional | — | — |
| `--metadata` | optional local YAML mapping of submitter-defined document metadata | Optional | — | — |

<a name="alternatives-1"></a>

Choose exactly one of `--list`; `--conversation`.
