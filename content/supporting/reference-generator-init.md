---
title: a-guavajam-static-website-generator init
abstract: Initialize an optional static website index using GuavaJam repository primitives.
metadata:
  Kind: Contract
  Topic:
  - Discovery
  - Setup
  Component: a-guavajam-static-website-generator
---

<a name="metadata"></a>

<a name="usage"></a>

```text
usage: a-guavajam-static-website-generator init [-h] --env ENV [--output OUTPUT]
                                                [--local]
                                                {index}
```

<a name="arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `kind` | Initialize a new index repository. | Required | — | `index` |
| `--env` | Explicit configuration environment file. | Required | — | — |
| `--output` | Destination for the new local index repository. | Optional | — | — |
| `--local` | Initialize locally, without GitHub operations. | Optional | no | — |
