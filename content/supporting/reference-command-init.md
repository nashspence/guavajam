---
title: "guavajam init"
abstract: "Initialize a work once, without accepting or publishing a draft."
metadata:
  Kind: Contract
  Topic: ["Source","Setup"]
  Component: "guavajam"
---

<a name="metadata"></a>

<a name="usage"></a>

```text
usage: guavajam init [-h] --env ENV [--output OUTPUT] [--local] [--attach ATTACH] {work}
```

<a name="arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `kind` | — | Required | — | `work` |
| `--env` | — | Required | — | — |
| `--output` | — | Optional | — | — |
| `--local` | Initialize locally, without GitHub operations | Optional | no | — |
| `--attach` | Existing software repository; create a local orphan worktree | Optional | — | — |
