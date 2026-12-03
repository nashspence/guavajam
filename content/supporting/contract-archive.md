---
title: "Source archive and independent recovery"
abstract: "The archive inventory, Git bundle and exact dependency checks needed to recover an edition without the original website."
metadata:
  type: contract element
  component: "guavajam"
  basis: authored
---

<a name="metadata"></a>

<a name="purpose"></a>

An *archive* is a saved package that can be checked and opened later. This one contains the selected edition, its Git history and the managed files that edition needs. Use [Save and recover a work](guide-preserve.md) to make and check one.

<a name="structure"></a>

## Archive structure

<a name="fields"></a>

| File or field | Meaning |
| --- | --- |
| ARCHIVE.json | guavajam.source-archive.v1 inventory with exactly schema, revision, manuscript, git_bundle_sha256, objects |
| source.bundle | Git bundle of the selected revision and all reachable objects; digest in git_bundle_sha256 |
| objects | Map keyed by sha256/digest.extension; each item records url, sha256, byte_count, content_type |
| objects/sha256/… | Verified saved dependency bytes |

<a name="recovery"></a>

The archive checker takes the expected full revision and external trust. It verifies the bundle digest, restores in an isolated bare repo, verifies the signed source offline, derives the required object inventory from the source, and compares identities and saved bytes. Missing or additional dependencies, unsafe paths, invalid signatures or wrong bytes fail. Managed media has its native validation. The archive cannot choose its own signing authority.

<a name="boundary"></a>

Bundle ancestry contains all reachable parents, not only first parents; a merged unrelated history can enlarge the archive. A saved archive preserves what it contains and does not establish a live remote's newest state. Acceptance continuity needs separately retained catalog evidence.

<a name="owner"></a>

See [native archive implementation](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/src/guavajam/source_archive.py), [archive tests](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/tests/guavajam/test_source_archive.py), [archive command](reference-command-archive.md), and [Preserving and recovering works](guide-preserve.md).
