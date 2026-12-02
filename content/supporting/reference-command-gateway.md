---
title: 'Native reference: guavajam gateway'
abstract: Plan/apply the public asset Worker and its certificate-managed Custom Domain.
metadata:
  Component: guavajam
  Basis: Native-generated
---

<a name="metadata"></a>

<a name="context"></a>

Native-generated parser facts for guavajam 0.1.0. Use these declarations in preference to authored invocation examples. The parser reference does not establish every runtime precondition or behavior. See [software versions](reference-distributions.md#versions) and the [manuscript](../manuscript.md) for authored walkthroughs.

<a name="prerequisites"></a>

**Declared operational context.** Run inside a work repository with an approved asset origin. Planning reads no provider credentials. Applying needs external Cloudflare and delivery-read S3 configuration, a reviewed target service and applicable zone/account authority; use CLOUDFLARE_ENV and S3_ENV. Never give the gateway private release or deletion authority.

<a name="usage"></a>

```text
usage: guavajam gateway [-h] [--apply]
```

<a name="arguments"></a>

| Argument | Meaning | Requirement | Default | Choices |
| --- | --- | --- | --- | --- |
| `--apply` | Deploy; otherwise print a plan without API writes | Optional | no | — |
