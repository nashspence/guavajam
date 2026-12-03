---
title: guavajam init
abstract: One-time GitHub repository bootstrap; never part of ordinary authoring or publication.
metadata:
  type: contract element
  component: guavajam
  version: 0.1.0
  basis: generated
---

<a name="metadata"></a>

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
