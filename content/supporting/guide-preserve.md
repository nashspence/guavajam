---
title: "Preserving and recovering works"
abstract: "Retain a complete exact source archive and independently verify recovered Git objects and dependencies."
metadata:
  Kind: Guide
  Topic: ["Preservation","Trust"]
  Component: "guavajam"
---

<a name="metadata"></a>

<a name="preserve"></a>

## Retain what defines the edition

<a name="materials"></a>

Retain the full edition SHA, independent publisher policy and verification keys separately from the archive. The archive includes reachable Git objects and each declared managed dependency; ordinary external links are not automatically preserved. A derived website is not a source archive.

<a name="export"></a>

```sh
guavajam archive export --revision "$REV" --directory ../edition-archive \
  --ssh-allowed-signers ../allowed-signers
```

<a name="check"></a>

## Recover in isolation

<a name="check-example"></a>

```sh
guavajam archive check --revision "$REV" --directory ../edition-archive \
  --ssh-allowed-signers ../allowed-signers
```

<a name="meaning"></a>

Check restores the Git bundle separately, verifies the exact revision under external trust, and checks dependency identities and bytes. No website or live source deployment is necessary. The check does not establish whether the remote has advanced; preserve a consumer's accepted catalog if continuity also matters. See [Source archive](contract-archive.md), [Archive command](reference-command-archive.md), and [Catalog](contract-catalog.md).
