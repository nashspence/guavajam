---
title: "Collection index, trust and retained state"
abstract: "Repository discovery configuration, independent trust, accepted checkpoints and Atom feeds."
metadata:
  type: contract element
  component: "a-guavajam-static-website-generator"
  basis: authored
---

<a name="metadata"></a>

<a name="purpose"></a>

An *index* lists repositories to follow. A *checkpoint* is a saved record of history already accepted. The list helps find works; the separate trust policy and retained checkpoints govern whether an update is accepted. Follow [Website generation and search](guide-read.md) for the reader path.

<a name="index"></a>

## Index configuration

<a name="index-example"></a>

```yaml
repositories:
  - https://example.org/work.git
```

<a name="index-rules"></a>

The index is a mapping with only repositories, a bounded list (at most 256) of distinct credential-free HTTPS repository URLs. No signer policies or branch settings belong in it. Index and trust YAML are at most 1 MiB, with duplicate keys, aliases, anchors and tags rejected.

<a name="trust"></a>

## Independent trust configuration

<a name="trust-example"></a>

```yaml
https://example.org/work.git:
  allowed_signers: trusted/work.allowed-signers
```

<a name="trust-rules"></a>

Each URL has exactly one SSH allowed_signers path or GPG fingerprints list, optionally public_keys. Fingerprints are 40 or 64 hexadecimal characters. Relative trust paths must stay within the operator's index repository; trust material does not come from candidate work content.

<a name="state"></a>

## Retained checkpoints

<a name="state-rules"></a>

Fetch only the selected public publication history; verify the exact ordered prefix and retained first-parent tip. Retain per-URL accepted catalogs independently of caches and membership changes. The Pages checkpoint state guavajam.index-checkpoint.v1 stores catalogs and feed under its schema; guavajam-state is protected checkpoint storage, not publisher authority. Failed verification cannot select incomplete output or reset prior trust.

<a name="feed"></a>

An individual work Atom feed derives entries from accepted editions, with signed committer time as the claimed date. Collection feed state (guavajam.collection-feed.v1) distinguishes observed membership events from publisher-claimed dates; a feed is a derived bounded discovery aid, not a complete history or acceptance proof. See [index command](reference-generator-index.md), [index initialization](reference-generator-init.md), and native [index](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/index.py) and [feed](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/feed.py) owners.
