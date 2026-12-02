---
title: 'Native reference: guavajam init'
abstract: One-time GitHub repository bootstrap; never part of ordinary authoring or publication.
metadata:
  Component: guavajam
  Basis: Native-generated
---

<a name="metadata"></a>

<a name="context"></a>

Native-generated parser facts for guavajam 0.1.0. Use these declarations in preference to authored invocation examples. The parser reference does not establish every runtime precondition or behavior. See [software versions](reference-distributions.md#versions) and the [manuscript](../manuscript.md) for authored walkthroughs.

<a name="prerequisites"></a>

**Declared operational context.** New work: supply a literal external environment file containing GUAVAJAM_REPO (owner/name), GUAVAJAM_TOOL_REF (full reviewed software SHA), GUAVAJAM_TITLE and GUAVAJAM_AUTHOR, even with --local. Git needs a configured commit identity; --output must be a new directory. Remote creation additionally needs gh authentication and permission to create the public repository and any configured signer secret. Attachment instead needs an existing software repository without a publication branch, title/author settings and a new external worktree. Signing and acceptance are separate.

<a name="usage"></a>

```text
usage: guavajam init [-h] --env ENV [--output OUTPUT] [--local] [--attach ATTACH] {work}
```

<a name="arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `kind` | Initialize a new work repository. | Required | — | `work` |
| `--env` | Explicit configuration environment file. | Required | — | — |
| `--output` | Destination for the new local repository or worktree. | Optional | — | — |
| `--local` | Initialize locally, without GitHub operations | Optional | no | — |
| `--attach` | Existing software repository; create a local orphan worktree | Optional | — | — |
