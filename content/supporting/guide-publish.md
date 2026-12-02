---
title: "Publishing and verifying editions"
abstract: "Move from reviewed source to accepted editions, independent signer verification and retained history."
metadata:
  Kind: Guide
  Topic: ["Publication","Trust"]
  Component: "guavajam"
---

<a name="metadata"></a>

<a name="accept"></a>

## Accept reviewed source

<a name="principle"></a>

Review the committed draft and its dependencies first. A trusted signed integration on the selected publication history makes an edition when the content tree changes. A signed draft elsewhere is not accepted. A fast-forward and a signed merge have different edition effects; see [Publication history](contract-publication.md).

<a name="prepare"></a>

For a draft with managed dependencies, qualify the exact reviewed revision using externally configured private read authority. Neither operation publishes.

<a name="prepare-example"></a>

```sh
S3_ENV=../private-read.env guavajam publication-prepare --revision "$REV"
S3_ENV=../private-read.env guavajam assets-qualify --revision "$REV"
```

<a name="prepare-details"></a>

See [Preparation](reference-command-publication-prepare.md) and [Private asset qualification](reference-command-assets-qualify.md). Configure publisher signing outside the source; independently configure consumer trust. A hosting provider's signature is not automatically a publisher signature.

<a name="verify"></a>

## Verify exact source

<a name="verify-example"></a>

```sh
guavajam publication-check --revision "$REV" --ssh-allowed-signers ../allowed-signers --offline
```

<a name="verify-details"></a>

Here REV is a full reviewed Git commit identity. The offline option verifies source and signature without claiming anonymous delivery. Omit it for online verification. Select a supporting document and explicit anchor for a passage citation. See [Publisher trust and citations](contract-trust.md) and [Publication check](reference-command-publication-check.md).

<a name="continuity"></a>

## Retain an accepted history

<a name="continuity-example"></a>

```sh
guavajam catalog-export --ssh-allowed-signers ../allowed-signers \
  --previous-catalog ../retained/CATALOG.json --output ../next/CATALOG.json
```

<a name="continuity-details"></a>

On first observation, omit the previous catalog. An existing output catalog supplies the retained baseline unless another is explicitly selected. Retain it independently of the work and cache. Use [incoming publication checks](reference-command-check-publications.md) for exact first-parent changes and [catalog export](reference-command-catalog-export.md) for the accepted history. The [catalog contract](contract-catalog.md) specifies the records and rejection conditions.

<a name="delivery"></a>

Acceptance and delivery remain distinct. Follow [Managing assets](guide-assets.md) when a reviewed edition requires private dependencies to become public. A source check does not perform that disclosure.
