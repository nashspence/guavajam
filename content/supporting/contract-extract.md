---
title: "Conversation extraction and reviewed GFM"
abstract: "Exact branch selection, accepted private inputs, transformation limits and metadata handoff."
metadata:
  type: contract element
  component: "a-chatgpt-conversation-archive-gfm-extractor"
  basis: authored
---

<a name="metadata"></a>

<a name="purpose"></a>

*Extraction* here means turning one selected conversation branch into a private file for review. It does not decide whether the statements are true or ready to publish. Follow [Review a conversation](guide-conversations.md) for that larger task.

<a name="inputs"></a>

## Inputs and selection

<a name="rules"></a>

The extractor accepts a private native capture or export ZIP with root conversations JSON members, or a conversations JSON input. --list emits IDs and titles locally and excludes output, tip and metadata selection. --conversation selects an exact ID; duplicate or absent matches fail. --tip overrides current_node. The selected parent chain determines the branch, rather than flattening all alternatives into one conversation.

<a name="output"></a>

## Output and review

<a name="output-rules"></a>

The output is a new .md review file outside Git worktrees, created without overwriting an existing destination and with private file permissions. Optional metadata is a literal local YAML mapping. The conversion preserves reviewed supported GFM, attribution and meaningful source structure and reports omissions or unsupported content. It never signs, publishes or authorizes public delivery. A resulting statement retains its attribution; it is not established as true by extraction.

<a name="owners"></a>

See [native extractor](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/some-implementations/a-chatgpt-conversation-archive-gfm-extractor/src/a_chatgpt_conversation_archive_gfm_extractor/extractor.py), [GFM transformation](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/some-implementations/a-chatgpt-conversation-archive-gfm-extractor/src/a_chatgpt_conversation_archive_gfm_extractor/gfm.py), [extractor tests](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/some-implementations/a-chatgpt-conversation-archive-gfm-extractor/tests/test_extract_chatgpt.py), [extractor command](reference-extractor.md), [supporting source](contract-supporting.md), and [native capture](contract-capture.md).
