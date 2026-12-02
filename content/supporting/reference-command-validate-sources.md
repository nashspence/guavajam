---
title: 'Native reference: guavajam validate-sources'
abstract: Strict, offline, fail-closed validator for GuavaJam source format v1. Pandoc is a required dependency; parser warnings fail CI. Git tracks the allowed source set; a public branch must be protected separately.
metadata:
  Component: guavajam
  Basis: Native-generated
---

<a name="metadata"></a>

<a name="context"></a>

Native-generated parser facts for guavajam 0.1.0. Use these declarations in preference to authored invocation examples. The parser reference does not establish every runtime precondition or behavior. See [software versions](reference-distributions.md#versions) and the [manuscript](../manuscript.md) for authored walkthroughs.

<a name="prerequisites"></a>

**Declared operational context.** Run inside the authoring Git worktree with Git and the pinned Pandoc available. Stage the intended content paths first. Checks read working-tree bytes at tracked paths; validate the committed revision separately before acceptance.

<a name="usage"></a>

```text
usage: guavajam validate-sources [-h]
```
