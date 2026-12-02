---
schema: guavajam.work.v1
title: GuavaJam
author: Nash Spence
language: en
rights: Apache-2.0
abstract: Conventions and tools for publishing, citing and preserving works through ordinary Git.
keywords:
  - Git
  - Publication
  - Provenance
  - Preservation
---

A work continues after its first publication. It is corrected, quoted, copied and read in places its author never anticipated. Years later, someone may want to return to a particular passage and know which edition they have found.

GuavaJam offers conventions and tools for publishing, citing and preserving works through ordinary Git.

[Manubot](https://doi.org/10.1371/journal.pcbi.1007128) connects collaborative writing and review with Git history and addressable manuscript versions. [Zenodo](https://help.zenodo.org/docs/deposit/manage-versions/) supports version-specific citation of deposited work; [Software Heritage](https://www.softwareheritage.org/mission/approach/) archives software source and identifies archived artifacts by content. Existing tools and combinations of them can serve a work well.

GuavaJam makes a particular set of publication rules explicit: which signed changes count as editions, how readers supply publisher trust independently, which files belong with an edition, and what must be retained to examine it again. These rules give authors and independent tools a shared basis for working with the same publication. [Related approaches and design choices](supporting/related-approaches.md) places them in a wider context.

<a id="model"></a>

## A work and its editions

A work brings a manuscript and any supporting source together in one Git repository. The manuscript gives the work a coherent account; supporting material gives readers somewhere to follow a question in depth. Authors write, revise and review using ordinary files and Git.

An edition is identified by a signed commit that changes the source and is accepted on the selected publication history. A signed draft can be checked without having become an accepted edition. Later revisions can correct or extend the work while earlier editions remain identifiable.

The [composition guide](supporting/guide-compose.md) describes how to prepare this source.

<a id="trust"></a>

## What a reader can check

A reader needs evidence that the copy they have matches the publication they intended to consult. GuavaJam uses Git's object identities and signatures to check accepted publication history. The reader supplies publisher trust independently of the source being checked. A document cannot make its own signing key trustworthy simply by including it.

Retaining a record of previously accepted history lets a reader reject a replacement or rollback of that history. It does not reveal every publication that might exist elsewhere.

These checks establish specific relationships among source, signing keys and accepted history. They leave the work's claims open to scrutiny. A valid signature does not establish truth, permission to publish third-party material or an independently witnessed publication date. The [publication guide](supporting/guide-publish.md) explains the evidence and its limits.

<a id="custody"></a>

## What belongs with the work

A figure, recording or other managed file may live outside Git. Its declared content identity lets a reader check the bytes against the edition that refers to them. Keeping those bytes privately, accepting the edition and authorizing public delivery are separate acts. Verification of a private copy is not permission to disclose it.

[Managing assets](supporting/guide-assets.md) describes how those responsibilities fit together.

<a id="interpretation"></a>

### From records to reviewed source

The same care applies to records from which a work is made. A captured conversation can supply useful context, but selecting and interpreting it requires judgment. The supplied archiver and extractor keep capture, private review and publication separate. The [conversation guide](supporting/guide-conversations.md) follows that path from an observed record to reviewed source.

<a id="representation"></a>

## More than one way to read

A website can make a work inviting. An index can help someone discover it; search can take them to a passage. GuavaJam allows those representations to change while citations continue to identify source by edition and document, and particular passages by their declared anchors.

A website's appearance and a search engine's ordering do not decide which editions a publisher accepted. The [reading guide](supporting/guide-read.md) describes the supplied views and the source references behind them.

<a id="recovery"></a>

## Returning to the work

For an edition to remain recoverable, someone must retain its Git objects and the managed files it uses. The expected edition identity and publisher trust material must be kept independently. GuavaJam's archive tools can then restore and check that edition without its original website, repository host or asset service.

Ordinary links to other websites are not automatically archived. Recovering a copy establishes what it contains; it cannot establish that the publisher has issued nothing newer. The retained Git objects and files can also be examined with other tools.

Preservation still requires people and institutions to keep copies, maintain access and carry knowledge forward. GuavaJam makes the materials needed for recovery explicit and provides checks for a recovered copy. Continued availability remains the work of its custodians. The [preservation guide](supporting/guide-preserve.md) describes what to keep and how to rehearse recovery.

<a id="software"></a>

## About this work

This documentation describes GuavaJam's publication conventions and supplied implementations. Its authored guides explain complete journeys; native-generated references take precedence over authored examples for the declarations they represent. The [reference manifest](guavajam-reference.json) records their exact software origin and file identities. [Software and releases](supporting/guide-software.md) explains which documentation applies to particular software and how that relationship is checked.

The aim is to leave a later reader enough evidence to return to the work, even as the tools around it change.

The documentation is offered under the [Apache License, Version 2.0](https://www.apache.org/licenses/LICENSE-2.0). Separately distributed dependencies retain their own notices.
