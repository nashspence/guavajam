---
title: "Publisher trust and citations"
abstract: "Independent signature policy, verified-source records, and exact document and passage locators."
metadata:
  Kind: Contract
  Topic: ["Trust","Publication","Reading"]
  Component: "guavajam"
---

<a name="metadata"></a>

<a name="trust"></a>

## Independent trust

<a name="policy"></a>

The consumer supplies SSH allowed signers or independently configured GPG fingerprints and public keys. A candidate's own files cannot authorize its publisher. Verification checks the exact full 40-character lowercase SHA-1 commit and source shape, not a mutable branch name or a hosting account. Validity is distinct from acceptance; use [Publication history](contract-publication.md).

<a name="citation"></a>

## Source citation

<a name="fields"></a>

The native source citation schema is guavajam.source-citation.v1. A citation records schema, hash_algorithm (sha1), revision, manuscript, optional document when citing a supporting source, optional anchor for a passage, and recommended_string. The document is the actual reviewed source path. The fragment must be an existing explicit anchor in that exact document. Recommended text is a presentation, not another identity.

<a name="verification"></a>

The verification record also carries tree, published, message, signer, citation_facts, document_titles, documents, anchors, media, and asset/media verification flags. A source-only offline check cannot assert online asset delivery. A provisional citation must not masquerade as accepted publication. Source claims do not prove an author's assertions or rights.

<a name="example"></a>

```sh
guavajam publication-check --revision "$REV" --ssh-allowed-signers ../allowed-signers \
  --document content/supporting/observation.md --anchor claim --offline
```

<a name="owner"></a>

See [native verification and citation builder](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/src/guavajam/publication_commit.py), [citation vocabulary tests](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/tests/guavajam/test_bibliography.py), and [publication-check arguments](reference-command-publication-check.md).
