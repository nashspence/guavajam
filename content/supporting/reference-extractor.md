---
title: 'Native reference: a-chatgpt-conversation-archive-gfm-extractor'
abstract: Convert one selected ChatGPT export branch to private GFM for review and redaction.
metadata:
  Component: a-chatgpt-conversation-archive-gfm-extractor
  Basis: Native-generated
---

<a name="metadata"></a>

<a name="context"></a>

Native-generated parser facts for a-chatgpt-conversation-archive-gfm-extractor 0.1.0. Use these declarations in preference to authored invocation examples. The parser reference does not establish every runtime precondition or behavior. See [software versions](reference-distributions.md#versions) and the [manuscript](../manuscript.md) for authored walkthroughs.

<a name="prerequisites"></a>

**Declared operational context.** Use the installed extractor, Git and pinned Pandoc. Provide a readable private native archive or conversations JSON; --list reports available IDs. Extraction needs a selected ID and a new .md file in an existing directory outside Git worktrees. Optional --tip selects an actual node and --metadata supplies a local literal YAML map. Review/redact before publication.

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
