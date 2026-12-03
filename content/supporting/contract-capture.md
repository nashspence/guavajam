---
title: "Native conversation capture"
abstract: "The browser extension's private archive, native graph, selected-branch evidence and limits of observation."
metadata:
  type: contract element
  component: "a-chatgpt-conversation-archiver-browser-extension"
  basis: authored
---

<a name="metadata"></a>

<a name="purpose"></a>

The browser extension saves a private record of a conversation. A conversation can have several branches: different paths through edits and replies. These rules state what the capture records and what it cannot establish. Follow [Review a conversation](guide-conversations.md) to take a selected branch toward a work.

<a name="scope"></a>

## Capture scope

<a name="permissions"></a>

The extension uses the current supported ChatGPT conversation tab, with activeTab and scripting permissions, not general browsing or a third-party upload service. Its native capture is read-only. The manifest and minimum Chrome version are declared by [software distributions](reference-distributions.md). The upstream service is external and can change; capture failure or missing material is not proof that the material never existed.

<a name="format"></a>

## Native archive

<a name="members"></a>

| Archive member | Content |
| --- | --- |
| conversations.json | Native conversation array; graph mapping with node IDs, parent/children, message data, current_node |
| selected-branch-pages.json | Independently fetched selected-branch pages, including cursor observations |
| archive-manifest.json | Native chatgpt.conversation-archive.v1 capture/audit report, graph identity, hashes, observed coverage and explicit limitations |

<a name="meaning"></a>

Preserve graph and alternative branches. The selected-branch audit can observe messages absent from the returned native mapping, and records pagination completion or limitations. It does not reconstruct missing messages into the native graph. A server-saved selected branch may differ from a user's presently visible choice. The native ZIP is private custody, not a GuavaJam publication.

<a name="owner"></a>

Native [capture implementation](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/some-implementations/a-chatgpt-conversation-archiver-browser-extension/src/capture.mjs), [capture fixtures and omission tests](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/some-implementations/a-chatgpt-conversation-archiver-browser-extension/tests/test_chatgpt_capture.mjs), and [GFM extraction](contract-extract.md).
