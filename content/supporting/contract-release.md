---
title: "Release evidence and version applicability"
abstract: "Keep software versions, format versions, generation provenance and accepted documentation editions distinct."
metadata:
  type: spec
  component: ["guavajam","a-guavajam-static-website-generator","a-chatgpt-conversation-archive-gfm-extractor","a-chatgpt-conversation-archiver-browser-extension"]
  basis: authored
---

<a name="metadata"></a>

<a name="purpose"></a>

*Provenance* describes where something came from. *Applicability* asks whether it still describes the software you selected. These are separate questions: the same documentation may remain useful after some software changes. The [recorded qualification checks](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json) preserve an example of that comparison.

<a name="identities"></a>

## Distinct identities

<a name="distinction"></a>

The coordinated software version comes from project metadata. A format identifier ending in v1 names a record format, not software version 1. An edition is a full Git commit SHA, not the software version or its ordinal in a displayed history. The native [distribution reference](reference-distributions.md#versions) records the currently declared version.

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

The current pre-v1 workspace has coordinated distribution versions. The specs distinguish supported interfaces from internal Python helpers and derived cache fields. Regeneration and passing tests alone do not establish that a change to a specified interface accords with the author's intent. Every distribution prepared by this repository, including the independently distributed browser archiver, requires an exact accepted documentation edition and external publisher trust. The evidence identifies the covered components; this release qualification creates no runtime dependency between implementations.

<a name="owners"></a>

See [artifact preparation](https://github.com/nashspence/guavajam/blob/22934734b68e5cb1902601f6632b62600e77c36d/tools/prepare_artifacts.py), [documentation qualification](https://github.com/nashspence/guavajam/blob/22934734b68e5cb1902601f6632b62600e77c36d/tools/documentation_qualification.py), [coordinated versions](https://github.com/nashspence/guavajam/blob/22934734b68e5cb1902601f6632b62600e77c36d/tools/version.py), [release workflow](https://github.com/nashspence/guavajam/blob/22934734b68e5cb1902601f6632b62600e77c36d/.github/workflows/prepare-release.yml), and [Configuration](contract-configuration.md).
