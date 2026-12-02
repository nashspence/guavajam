---
schema: guavajam.work.v1
title: GuavaJam — Publication and Source Tools
author: Nash Spence
language: en
rights: Apache-2.0
abstract: A task-oriented guide to independent Git publication histories, source validation, publisher trust, private assets, public delivery, and recoverable editions, with generated native core command references.
---

<a id="scope-guide"></a>
## Reading and using this work

GuavaJam treats a publication as a history of reviewed source in Git. This guide covers the installed `guavajam` core CLI: its publication model, the source workflow, the private-to-public asset boundary, and preservation. The generated supporting documents describe every command declared by that dispatcher, using the same parsers that the commands execute. The static website generator, conversation archiver browser extension, and archive GFM extractor are separate implementations with their own commands and responsibilities.

Start with the publication model to understand what an edition means. Use the private-draft workflow while writing, the verification and release sections when accepting an edition, and the archive workflow when preserving or restoring one. Read the generated command reference for exact option spellings, defaults, choices, and required argument groups. Examples use `REV` for a full reviewed 40-character Git commit SHA and `TIP` for the exact reviewed remote publication tip. Paths such as `../allowed-signers` are operator-provided inputs outside the work.

<a id="model-authority"></a>
## Publication authority and editions

One repository hosts one ordinary work on `refs/heads/guavajam`. Administrative infrastructure or software can remain on `main` or another default branch, with a separate root history. Discovering a work does not run that software. A signed draft on another branch is reviewable source; it becomes a publication only when accepted into the selected first-parent publication history.

An edition is a content-changing accepted commit. The content tree includes `content/manuscript.md`, supporting sources under `content/supporting/`, and other tracked publication inputs. Its identity is the accepted Git commit, rather than a counter or a specially formatted commit message. An unchanged content tree can advance the accepted tip without creating another edition. A signed merge represents its integrated content once; a fast-forward can accept several separately signed content changes.

A consumer supplies publisher trust independently. A key, catalog, or setting found inside candidate publication source cannot authorize its own publisher. SSH trust uses an externally retained allowed-signers file. GPG verification requires independently configured fingerprints and public keys. Accepting a hosting provider's merge signature as a publisher signature requires an explicit trust decision; its presence alone does not make the provider the publisher.

Retained catalogs preserve accepted edition sequences and first-parent tips. Missing publication refs, rewinds, signer failures, or moving an accepted revision off first-parent history must not silently replace a consumer's checkpoint. Keep that retained state when replacing a source cache or removing and re-adding a repository URL. The source cache and the trust decision have different responsibilities.

<a id="model-source"></a>
## Source, metadata, and citations

The manuscript's YAML front matter supplies its title, author, language, rights, and optional bibliographic facts. The body contains the work itself. Put title and author in metadata so a renderer can present them once. Supporting documents use their own title and optional abstract and categorical metadata. Their paths are flat `content/supporting/<slug>.md` files. Every top-level supporting body block has its own explicit stable anchor; supporting headings begin at H2 and maintain a coherent outline.

Use explicit stable anchors for passages that should remain individually citable. A manuscript can link to an anchored supporting claim with a relative destination such as `supporting/reference-command-publication-check.md#usage`. Supporting documents use local explicit fragments, HTTPS, or mail links under the native GFM rules. A heading's automatically derived browser ID is not a substitute for the reviewed explicit source anchor.

A citation identifies an exact edition and, when relevant, its actual supporting-document path and stable passage anchor. The core can produce source-backed citation facts without a particular website. A generated website is a reading and navigation implementation; the signed source, verified dependencies, and externally retained trust remain the basis for verification and recovery. The [generated source facts](supporting/reference-source-contract.md#facts) record the native rights and identifier vocabulary, publication locator, package identity, and image/asset limits for this documentation's declared scope.

<a id="task-initialize"></a>
## Start a work without signing configuration

Create an external owner-only settings file with `GUAVAJAM_TITLE`, `GUAVAJAM_AUTHOR`, and, for a new repository, `GUAVAJAM_REPO=owner/work` and `GUAVAJAM_TOOL_REF` set to a full reviewed GuavaJam software commit. Optional settings include language, rights, and an external `GUAVAJAM_ALLOWED_SIGNERS` path. Publisher trust and signing configuration can wait until publication.

```sh
guavajam init work --env ../work.env --output ../new-work --local
```

The local initializer creates administrative infrastructure on `main` and leaves an unborn orphan `guavajam` branch with an untracked manuscript draft. It does not sign or publish that draft. Omitting `--local` uses `gh` to create a public GitHub repository and push administration; supplying signer trust also requires Actions-secret permissions. Review the pinned administrative workflow before using its manual draft validation or accepted-history audit.

For an existing software repository, attach a separate private worktree instead:

```sh
guavajam init work --env ../work.env --attach . --output ../work-draft
```

Attachment requires a new external worktree directory, an existing repository root without symlink ancestors, and no existing publication branch. It leaves the software checkout, files, refs, tags, and local configuration intact. Edit and stage the draft with ordinary Git commands. See the [native initializer reference](supporting/reference-command-init.md#usage).

<a id="task-draft"></a>
## Validate a private draft

Stage the files that belong to the work, then run the source validator from that Git worktree:

```sh
git add content
guavajam validate-sources
```

This checks tracked source with the pinned native Pandoc/GFM path, bibliographic metadata, explicit anchors and links, source custody, and declared media structure. It does not establish publisher trust or authorize public assets. Missing tracked sources, invalid metadata, unsupported links, native private conversation inputs, or malformed supporting anchors fail the check. The [source validator reference](supporting/reference-command-validate-sources.md#usage) has no positional arguments.

Commit a draft for exact-revision preparation when its dependencies need qualification:

```sh
S3_ENV=../private-read.env guavajam publication-prepare --revision "$REV"
S3_ENV=../private-read.env guavajam assets-qualify --revision "$REV"
```

`publication-prepare` validates the committed work and its private dependencies and reports its prepared identities. `assets-qualify` reports the exact draft's privately verified asset count and keeps public-delivery verification false. Neither command signs source or writes a public release mapping. Add `--require-retention` when current Object Lock protection is required. Missing or mismatched bytes, private integrity pins, source declarations, or requested retention fail qualification. These commands read a correctly scoped S3 credential file through `S3_ENV`; do not place it in tracked source. See [preparation](supporting/reference-command-publication-prepare.md#usage) and [private qualification](supporting/reference-command-assets-qualify.md#usage).

<a id="task-check-edition"></a>
## Verify one exact signed source

Configure Git signing only when accepting source. The signing key belongs to the publisher's environment. Consumers use public verification policy, not that private key. To inspect a signed commit without contacting public asset delivery:

```sh
guavajam publication-check --revision "$REV" --ssh-allowed-signers ../allowed-signers --offline
```

The result includes verified publication/source and citation facts. Omitting `--offline` also checks referenced delivery; `--document content/supporting/note.md --anchor claim` requests an actual supporting passage citation. The alternate GPG trust option is `--trusted-gpg-fingerprint`, using independently available verification keys. Wrong signers, invalid source, nonexistent passage anchors, and missing document paths fail. An exact source check can inspect a signed draft; it does not prove that the commit is an accepted edition. See the [native signature/citation reference](supporting/reference-command-publication-check.md#usage).

<a id="task-audit"></a>
## Audit accepted publication changes

`check-publications` selects accepted content changes from the publication branch. An optional `--base` must remain on that first-parent history, including when `--all` requests the full history. Set exactly one external publisher policy: `GUAVAJAM_PUBLISHER_SSH_SIGNERS` contains the allowed-signers text; the GPG alternative uses `GUAVAJAM_PUBLISHER_GPG_FINGERPRINTS` and independently supplied `GUAVAJAM_PUBLISHER_GPG_PUBLIC_KEYS`.

```sh
guavajam check-publications --ref refs/heads/guavajam --base "$BASE" --offline
```

Supply those public trust settings through the operator or trusted administrative workflow. The command reports the number of verified incoming editions. Its default online path also checks dependencies; `--require-retention` requires online verification. A first-parent demotion, absent trust policy, wrong signer, invalid source, or failed asset verification rejects the audit. See the [incoming-history reference](supporting/reference-command-check-publications.md#usage).

Export a retained catalog with the same independent trust decision:

```sh
guavajam catalog-export --ssh-allowed-signers ../allowed-signers --previous-catalog ../retained/CATALOG.json --output ../next/CATALOG.json
```

The output contains discovered edition identities and the accepted tip. Retain it outside candidate source for subsequent comparisons. On an initial observation omit `--previous-catalog`; use `--ref` for a deliberately selected local branch or exact revision. Catalog comparison rejects accepted-history changes; a cache or website cannot replace that trust decision. See the [catalog export reference](supporting/reference-command-catalog-export.md#usage).

<a id="task-stage-assets"></a>
## Identify and privately stage assets

A work with managed assets declares its canonical approved HTTPS asset origin in `content/asset-policy.json`. Content-addressed URLs use the verified SHA-256 digest and approved extension. An origin policy is source data; storage access and release authority come from external operator configuration. Source code, metadata, and filenames alone cannot authorize the served bytes.

```sh
guavajam prepare-asset ./figure.png
S3_ENV=../staging.env guavajam assets upload ./figure.png
```

`prepare-asset` prints the object key, canonical URL, content type, immutable cache policy, and byte count without uploading. It validates supported images; other permitted files use opaque downloads. `assets upload` stages bytes and private integrity information and prints the privately verified URL. Typed MP3, MP4, and VTT upload paths validate media and use their native typed handling; use reviewed media declarations for inline playback. Uploading does not make an object public. Invalid or oversized bytes, forbidden native conversation input, missing origin policy, insufficient credentials, and conflicting object identities fail. Read [asset preparation](supporting/reference-command-prepare-asset.md#usage) and the [upload subcommand](supporting/reference-command-assets.md#upload-usage).

To inspect a stored identity and optionally extend its retention:

```sh
S3_ENV=../pin.env guavajam asset-pin sha256/REVIEWED_DIGEST.png
S3_ENV=../pin.env guavajam asset-pin sha256/REVIEWED_DIGEST.png --retain-until "$EPOCH_MILLISECONDS" --retention-mode governance
```

This hashes the stored object, verifies its native bytes, and writes a private integrity pin. Retention extension requires an explicit time and supported mode; use credentials with that responsibility. It does not write a public release record. Wrong bytes or versions, unsupported retention, and attempts to weaken the required state fail. See the [pinning reference](supporting/reference-command-asset-pin.md#usage).

<a id="task-release-assets"></a>
## Authorize public delivery for an accepted edition

Review both the exact signed edition `REV` and exact remote publication tip `TIP`. Preparation credentials and release-prefix credentials have distinct responsibilities. Plan first:

```sh
S3_ENV=../private-read.env guavajam assets-release --revision "$REV" --expected-tip "$TIP" --release-env ../release.env --ssh-allowed-signers ../allowed-signers
```

The command fetches the operator-configured remote publication ref, verifies the exact expected tip and accepted first-parent edition, and checks prepared bytes and mappings. Add `--apply` only when public disclosure is intended. The tip is rechecked before the first public write. `--require-retention` requires current retention evidence. A valid signed side-branch draft, changed remote tip, wrong publisher, or inconsistent mapping cannot authorize delivery. See the [release reference](supporting/reference-command-assets-release.md#usage).

Public eligibility and identity mappings are monotonic. A failure after some mappings were issued does not retract them. Reconcile and retry the same revision; preserve already issued mappings. A private pin, temporary lease, or an uploaded blob alone does not grant public access.

After release, check the working source's anonymous delivery:

```sh
guavajam verify-assets
```

This verifies referenced public bytes and media declarations and reports a verified object count. Private-only assets are expected to fail public-delivery verification. It does not upload, sign, or release anything. See the [public asset verification reference](supporting/reference-command-verify-assets.md#usage).

<a id="task-maintain-assets"></a>
## Maintain assets and retire drafts

Preview collection with `guavajam assets gc` using externally scoped inventory credentials. Retention considers the complete publication ancestry, remote branch/PR tip trees, local roots, leases, pins, and permanent release records under the scanner's bounds. It requires complete unmodified Git history and a stable remote-root inventory. This does not establish that every private draft in another clone has been inventoried; retain the appropriate private leases and roots separately. Do not infer deletion safety from an absent current-edition reference.

The destructive collection path is guarded for a trusted GitHub Actions maintenance workflow. Request it through the administrative branch:

```sh
APPLY=0 guavajam asset-workflow request-gc
BRANCH=feature/draft HEAD_SHA="$DRAFT_TIP" guavajam asset-workflow request-retire
```

`APPLY=1` requests a sweep rather than a preview; pause concurrent uploads, releases, lease changes, and branch/PR changes until the queued operation finishes. Retirement uses an exact reviewed branch tip and an atomic compare-and-delete lease. It protects `guavajam`, `main`, and the actual default branch, refuses branches used by open PRs, and keeps separate token authority. `asset-workflow retire` is the trusted Actions-side operation, not a way to bypass those requirements. See the [collection parser](supporting/reference-command-assets.md#gc-usage) and [workflow dispatcher](supporting/reference-command-asset-workflow.md#usage).

Configure the narrow maintenance App's branch-deletion ruleset through a plan and explicit apply:

```sh
ASSET_APP=reviewed-app-slug guavajam asset-policy
ASSET_APP=reviewed-app-slug guavajam asset-policy --apply
```

The App must have the expected narrow permissions. Independent active no-bypass deletion protection must already cover administrative/default branches and the publication branch; publication also requires non-fast-forward protection. Automatic branch deletion must be disabled. The tool fails on drift or missing protection rather than changing those independent safeguards. See the [policy configuration reference](supporting/reference-command-asset-policy.md#usage).

<a id="task-gateway"></a>
## Plan or deploy the Cloudflare gateway implementation

`guavajam gateway` prints the authenticated, identity-pinned S3 delivery plan for the source's approved asset origin. That plan does not read credentials or call provider APIs. This command owns the Cloudflare Worker deployment path; a different deployment may use another compatible gateway without changing publication authority.

```sh
guavajam gateway
CLOUDFLARE_ENV=../cloudflare.env S3_ENV=../delivery-read.env guavajam gateway --apply
```

Applying reads external Cloudflare account/token and S3 delivery configuration, verifies the configured target, and installs Worker bindings and its certificate-managed Custom Domain. A new domain requires `CLOUDFLARE_ZONE_ID`; `ASSET_WORKER` selects the reviewed Worker name. Use delivery-read authority for the Worker. An absent origin, invalid name, conflicting existing service/host, or provider rejection fails the operation. Private pins do not make delivery public; released mappings are still required. See the [gateway reference](supporting/reference-command-gateway.md#usage).

<a id="task-preserve"></a>
## Preserve and recover exact source

A complete source archive contains the signed Git objects and a verified copy of each referenced dependency. Export outside the checkout with independent publisher trust:

```sh
guavajam archive export --revision "$REV" --directory ../edition-archive --ssh-allowed-signers ../allowed-signers
guavajam archive check --revision "$REV" --directory ../edition-archive --ssh-allowed-signers ../allowed-signers
```

Export refuses an existing destination and verifies the selected source and dependencies. Check restores Git objects in isolation and verifies saved bytes and source against the independently retained revision and public trust policy. It does not need to run source programs or depend on a particular generated website. Preserve the expected revision and trust separately from the archive; a bundle supplied by a stranger cannot choose its own publisher. Tampered Git objects, missing dependencies, invalid signatures, and mismatched hashes fail recovery. See the [archive reference](supporting/reference-command-archive.md#usage).

<a id="task-resources"></a>
## Export installed resources

```sh
guavajam resources credentials --output ../assets.env
guavajam resources preview --output ../preview.svg
```

The resource exporter writes an installed credential template or sample preview asset to a new destination. It does not contact a provider or require a Git worktree or website implementation. The credential template contains configuration names and placeholders; fill it privately and retain its owner-only permissions. Existing paths and symlinks are rejected instead of overwritten. The [resource reference](supporting/reference-command-resources.md#usage) is generated from the actual export choices.

<a id="reference-custody"></a>
## Authored explanation and generated facts

This manuscript is authored guidance. Files named `reference-*` in the supporting directory are generated from native core parsers, constants, a metadata sample checked by the native validator, and package metadata. The signed content also carries `guavajam-reference.json`, recording the generated file set, checksums, declared scope, tool versions, and software origin. Developer checks regenerate the complete owned set and reject missing, unexpected, altered, or stale output. Working-copy previews identify themselves and cannot claim a clean software revision.

Matching generated facts establishes mechanical consistency within that declared scope. It does not prove every statement of behavior. Source, signature, history-continuity, storage, retention, archive, and transport tests exercise their native owners. An edition's software origin records where its references were generated; applicability to later software requires a separate review of facts, scope, and behavior. Keep post-build software artifact hashes outside the publication source so edition and artifact identities do not depend on one another in a circle.

<a id="rights-notices"></a>
## Rights and notices

Copyright 2026 Nash Spence. This documentation and its generated core reference material are offered under the [Apache License, Version 2.0](https://www.apache.org/licenses/LICENSE-2.0). Separately distributed dependencies retain their own license notices. The work's rights field identifies this publication's terms; it does not grant permission for third-party material an author has no authority to license.
