---
schema: guavajam.work.v1
title: GuavaJam
author: Nash Spence
language: en
rights: Apache-2.0
abstract: Conventions and tools for publishing, citing and preserving works through ordinary Git.
keywords:
  - git
  - publication
  - provenance
  - preservation
---

A work continues after it is first shared. Someone corrects a sentence. Someone else quotes it, saves a copy or passes it to a friend. Years later, a reader may want to return to that passage and understand which version they have found. Keeping that thread takes clear records, usable copies and people willing to care for them.

Before choosing GuavaJam, please explore the other options available to you, including those not named here. Read their own documentation. Try a small example of your work, make a change, and see what another person can check and recover. Gather evidence about the costs, limits and day-to-day work involved before deciding that the software described here is a good fit. Your existing tools, an institutional archive or a combination of approaches may already serve you well.

There are several ways to begin. [Manubot's 2019 account of collaborative writing](https://doi.org/10.1371/journal.pcbi.1007128) shows how authors can review changes through Git, retain manuscript versions readers can refer back to and add independent records of when those versions existed. [Quarto manuscripts](https://quarto.org/docs/manuscripts/) bring an article and several reading formats together with *computational notebooks*, documents that combine text, code and its results. Readers can obtain the source files. [dokieli](https://dokie.li/) puts writing and annotation in the browser. [ReScience C](https://rescience.github.io/write/) makes running the code and comparing its results part of public review. These approaches offer useful starting points for different working habits and kinds of evidence.

GuavaJam offers conventions and tools for publishing, citing and preserving works through [Git](https://git-scm.com/), a system that records changes to files and lets people keep copies of their history. It makes a particular agreement explicit: which changes become published editions, how a reader checks who accepted them, which files belong with them, and what must be kept to examine them again. The rest of this manuscript explains that agreement alongside the choices and responsibilities it leaves with you.

Consider it if you want to work in Git and are prepared to keep the evidence your role needs. Publishers manage *signing keys*, secret data used to sign records. Readers obtain trustworthy information about the publisher's public keys. People preserving the work retain its files and rehearse recovery. The examples here can help you investigate those responsibilities. Successful examples show what happened under their stated conditions; your own material and requirements need their own checks. [Choose software and check its evidence](supporting/guide-software.md) helps you identify the exact software described by a documentation edition before trying it.

<a id="model"></a>

## A work and its editions

A GuavaJam work brings a manuscript and its supporting source together in a *repository*: a collection of files with their recorded history. The manuscript gives the work a connected account. Supporting documents let a reader pursue a task or inspect a rule in detail. Authors write, revise and review ordinary files.

Git records a change in a *commit*, a snapshot linked to earlier snapshots. GuavaJam recognizes an *edition* when a signed commit changes the work's source and meets the rules of its selected publication history. A checked signature on a draft does not, by itself, make the draft an accepted edition. Later editions can correct or extend the work while earlier ones remain identifiable.

This builds on a familiar practice: keep the work, keep the changes, and make it clear which version someone is discussing. GuavaJam supplies a shared procedure for deciding which changes count as publication, so separate tools can reach the same answer from the same evidence.

To try that procedure, [install GuavaJam from its public repository](supporting/guide-install.md). Then [make your first work](supporting/guide-compose.md): a small local exercise in writing, accepting two editions, checking a citation and detecting a return to older history. The installation can also serve the other workflows; you do not need to create the example work each time.

<a id="trust"></a>

## What a reader can check

A *digital signature* is evidence that a particular key signed particular data. Git already provides [commit signature checks](https://git-scm.com/docs/git-verify-commit). GuavaJam uses them with its source and publication rules to examine the history a publisher presents.

The reader still needs a reason to associate the key with the intended publisher. That reason must come from outside the work being checked: a document cannot make its own key trustworthy by including it. This distinction has substantial precedents. [Nanopublications](https://nanopub.net/docs/guidelines/) connect claims with information about their origin and publication; their [account of trust](https://nanopub.net/docs/handbook/trust-and-approval/) also separates confidence in a key's owner from approval of that owner's claims.

When a GuavaJam reader keeps a record of previously accepted history, later checks can reject its replacement or *rollback*, a return to an earlier state. This protects the continuity the reader has actually observed. It cannot reveal every edition the publisher may have shown to someone else.

The limits matter as much as a successful check. A signature does not establish that a statement is true, that someone had permission to publish another person's material, or that an independent witness saw it at the date written in the record. Manubot's optional timestamping illustrates a separate way to gather evidence about when material existed. Assessing claims and permissions remains work for people and institutions.

[Follow a publication](supporting/guide-publish.md) to obtain source from a publisher, supply your own trust information and keep a record for later checks. The workflow explains what each result lets you conclude.

<a id="custody"></a>

## What belongs with the work

A work may depend on a photograph, recording or dataset stored outside Git. Managing such files alongside history is an established pattern: [DataLad](https://docs.datalad.org/en/maint/related.html), for example, uses Git and git-annex to keep track of data held outside ordinary Git storage.

GuavaJam records the identity of each managed file that an edition uses. A *checksum*, a value computed from the file's bytes, helps a reader check that an available copy matches that record. Keeping a matching copy is a matter of *custody*: responsibility for holding it and controlling access to it.

Private custody, acceptance of an edition and permission to deliver a file publicly are separate decisions. Checking a private copy does not authorize its disclosure. The person responsible for the work must decide what can be shared and arrange for the required copies to remain available.

[Manage the files a work uses](supporting/guide-assets.md) to follow those decisions from private storage through publication and delivery. The workflow also identifies the checks needed for the storage service you choose.

<a id="interpretation"></a>

### From records to reviewed source

The same care applies to records from which a work is made. A captured conversation can preserve useful context. Choosing passages, interpreting them and deciding whether they may be shared still requires judgment. The captured record has a different role from an author's considered account.

The supplied conversation archiver and extractor keep capture, private review and publication separate. [Turn a conversation record into reviewed source](supporting/guide-conversations.md) to follow that path. The resulting work should explain what its evidence supports and what the author has added through interpretation.

<a id="representation"></a>

## More than one way to read

A website can make a work inviting. Search can help someone find a passage; a citation can help them return to it. The source needs to remain identifiable as its presentation changes.

Existing services offer different kinds of support here. [Zenodo](https://help.zenodo.org/docs/deposit/manage-versions/) gives deposited versions their own identifiers. Its [file policy](https://help.zenodo.org/docs/deposit/manage-files/#modify-files-after-publication) also permits some corrections without changing a *DOI*, the identifier of a published record. That identifier should not be treated as a checksum. [Software Heritage](https://www.softwareheritage.org/mission/approach/) combines a source archive with identifiers computed from the material; its [identifiers with added context](https://www.swhid.org/swhid-specification/v1.2/6.Qualified_identifiers/) can also name fragments. [Trusty URIs](https://doi.org/10.1109/TKDE.2015.2419657) likewise explore verifiable references to material and its dependencies. Identifying, checking and keeping a copy are connected responsibilities, each needing its own evidence.

A GuavaJam citation names an edition and document, and can name a passage through an *anchor*, a stable label in the source. A new website can present that source differently while retaining those references. A website's appearance and a search engine's ordering do not decide which editions the publisher accepted.

[Read and discover works](supporting/guide-read.md) to explore the supplied reader, search and source references. If you want to build a reading site or process conversation records, [add an optional tool](supporting/guide-tools.md) to your existing installation. [Prepare browser search](supporting/guide-search.md) so readers can search text and filter the documents in a generated site. These tools have separate responsibilities; choosing one does not require adopting all of them.

<a id="recovery"></a>

## Returning to the work

Preservation begins long before a website disappears. Someone must know what belongs with the work, keep copies and check that they can still be used. [BagIt](https://datatracker.ietf.org/doc/html/rfc8493) describes packages with file inventories and checksums. [OCFL](https://ocfl.io/1.1/spec/) describes a layout for versioned digital objects that can be understood independently of one application. These are established ways to make stored material easier to inspect and recover. Git's own [bundle files](https://git-scm.com/docs/git-bundle) can carry repository history without a running server.

GuavaJam's archive tools gather the Git history leading to the selected edition and the managed files that edition needs. The expected edition identity and publisher trust information must be retained independently. Together, these materials let a reader restore and check that edition without its original website, repository host or asset service.

An archive does not automatically capture ordinary links to other websites or all the managed files used by older editions. Recovering a copy establishes what it contains; it cannot establish that the publisher has issued nothing newer. A checksum helps detect changed bytes, while a signature needs an independently trusted key. Neither keeps a missing copy available.

[Keep and recover a work](supporting/guide-preserve.md) to make a copy and rehearse restoring it. Consider who will repeat those checks, hold additional copies and carry the necessary knowledge forward. Repository services and institutional preservation arrangements may be valuable alongside your own copies. Mentioning those services and formats here does not mean that GuavaJam implements them or that an integration has been tested.

<a id="software"></a>

## About this work

This manuscript brings the purpose, context and limits of GuavaJam together. Its supporting documents have two roles. A *guided workflow* leads you from a stated starting point to an observable result. A *contract element* records a precise part of the software's rules, such as a command's accepted inputs, a file format or a condition under which an operation fails. Workflows lead to the relevant contract elements when you need that detail.

Reusable work has its own workflow. Installation prepares tools for many tasks; returning to those tools should not require repeating a sample publication. [Return to your installed tools](supporting/guide-resume.md) when you open a fresh terminal. Each workflow should make clear what it expects you to bring, what changes during the task and what you can carry into the next one.

Some contract elements are written by an author; others are generated from definitions in the software. Generated references take precedence over examples for the definitions they represent. The [*reference manifest*](guavajam-reference.json), an inventory of those files and their identities, records their exact software origin. Tests and implementation supply further evidence about behavior. A short example, a generated definition and a tested result each support different conclusions.

The aim is to leave a later reader enough evidence to return to the work as the tools around it change. Whether this approach suits your work is a question for your own investigation. Keep what helps, question what is claimed and compare what you observe.

The documentation is offered under the [Apache License, Version 2.0](https://www.apache.org/licenses/LICENSE-2.0). Separately distributed dependencies retain their own notices.
