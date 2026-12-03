---
title: guavajam assets
abstract: Upload original images or conservatively collect abandoned asset objects.
metadata:
  type: contract element
  component: guavajam
  version: 0.1.0
  basis: generated
---

<a name="metadata"></a>

<a name="usage"></a>

```text
usage: guavajam assets [-h] {upload,gc} ...
```

<a name="upload-section"></a>

## upload

<a name="upload-purpose"></a>

Verify and stage an original asset privately.

<a name="upload-usage"></a>

```text
usage: guavajam assets upload [-h] image
```

<a name="upload-arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `image` | Local original asset file. | Required | — | — |

<a name="gc-section"></a>

## gc

<a name="gc-purpose"></a>

Conservatively identify and collect eligible abandoned assets.

<a name="gc-usage"></a>

```text
usage: guavajam assets gc [-h] [--apply]
```

<a name="gc-arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `--apply` | Collect verified eligible objects; otherwise report a plan. | Optional | no | — |
