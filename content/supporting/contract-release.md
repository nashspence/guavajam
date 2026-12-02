---
title: "Release evidence and version applicability"
abstract: "Keep software versions, format versions, generation provenance and accepted documentation editions distinct."
metadata:
  Kind: Contract
  Topic: ["Software","Publication","Trust"]
  Component: ["guavajam","a-guavajam-static-website-generator","a-chatgpt-conversation-archive-gfm-extractor","a-chatgpt-conversation-archiver-browser-extension"]
---

<a name="metadata"></a>

<a name="identities"></a>

## Distinct identities

<a name="distinction"></a>

The coordinated software version comes from project metadata. A format identifier ending in v1 names a record contract, not software version 1. An edition is a full Git commit SHA, not the software version or its ordinal in a displayed history. The native [distribution reference](reference-distributions.md#versions) records the currently declared version.

<a name="origin"></a>

## Generation and applicability

<a name="origin-detail"></a>

Native reference generation uses the software owners and exact clean origin. The reference manifest records its scope, software origin and owned generated file identities. Release qualification independently regenerates the recorded origin, compares native facts and owned bytes against the selected code, and requires an explicit review when software trees differ. Matching mechanical facts does not establish behavioral equivalence; the native tests and reviewed promises remain necessary.

<a name="release"></a>

## Prepared artifact evidence

<a name="evidence"></a>

The existing guavajam.prepared-artifacts.v1 evidence records version, packages, software identity, verified_tools, documentation association, artifact_checks and artifact names with actual SHA-256 hashes. SHA256SUMS includes evidence and prepared artifacts. Preparation does not issue a release. Keep the completed evidence with immutable released artifacts and link to the exact selected accepted documentation edition. A release must not select an arbitrary latest edition or a signed but unaccepted draft.

<a name="history"></a>

An editorial clarification may create a new documentation edition without rebuilding software. The original release's association remains unchanged. A later software revision may select an earlier edition only if applicable scope, native facts, behavioral checks and explicit review agree. A changed documented coordinated version requires regenerated version reference. No new documentation identity counter or per-document release directory is needed.

<a name="boundary"></a>

The current pre-v1 workspace has coordinated distribution versions. Document supported contracts deliberately; do not turn every importable Python helper or derived cache field into a compatibility promise. Regeneration and passing tests cannot by themselves authorize a changed public commitment. The independently distributed browser archiver has its own capture/build responsibility; a release association should identify the relevant documented component without creating a runtime dependency.

<a name="owners"></a>

See [artifact preparation](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/tools/prepare_artifacts.py), [documentation qualification](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/tools/documentation_qualification.py), [coordinated versions](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/tools/version.py), [release workflow](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/.github/workflows/prepare-release.yml), and [Configuration](contract-configuration.md).
