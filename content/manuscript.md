---
schema: guavajam.work.v1
title: GuavaJam
author: Nash Spence
language: en
rights: Apache-2.0
abstract: A system for publishing works whose source, identity and recorded context can remain independently verifiable.
keywords:
  - Git
  - Publication
  - Provenance
  - Preservation
---

Someone who publishes a work may want it to remain readable and identifiable long after the systems used to publish it have changed.

A website can serve that purpose, but keeping a website available is not the same as preserving what was published. Its contents may change, its dependencies may disappear, and the systems that help readers find a work can acquire authority that belongs to the work itself.

GuavaJam separates the work from the systems used to distribute and discover it.

<a id="model"></a>
## Make the work the durable thing

A work consists of reviewed source in a Git repository. Its manuscript gives the work unity. Supporting documents and other declared source preserve material that belongs with it, without requiring every reader to encounter that material at once.

An edition is identified by an accepted signed change to the committed source. It is not identified by a website, a title, a release counter or the place where it happens to be read.

[Composing a work](supporting/guide-compose.md) explains what belongs in the source and how to maintain it.

<a id="trust"></a>
## Distinguish what can be verified

A signature relates a signing key to particular Git objects. Whether that key is trusted to publish a work is a separate decision, made independently by the consumer. Acceptance also depends on the history in which the signed change occurs.

Verification can establish the correspondence of source and verified dependencies to an edition. It cannot establish the truth of its statements, the correctness of its declared rights, or that no newer edition exists elsewhere. A date recorded in a signed commit is not an independent timestamp.

[Publishing and verifying editions](supporting/guide-publish.md) explains acceptance, trust and retained history.

<a id="custody"></a>
## Keep custody distinct from disclosure

Some works refer to files stored outside Git. Their identities can be recorded in the source without granting public access to private storage.

GuavaJam separates preparation, acceptance and public asset delivery. Verifying bytes held privately is not permission to disclose them; authorizing delivery does not make the statements they accompany true.

[Managing assets](supporting/guide-assets.md) explains the private and public boundaries.

<a id="representation"></a>
## Let representations change

Readers need ways to find works, choose editions and cite particular passages. Those conveniences need not become part of publication authority. Metadata describes the work or a document; it does not establish the truth of its description.

GuavaJam can verify source without requiring a particular website generator. A derived view can be replaced while the signed edition and its cited passages retain their identities.

[Reading and discovering works](supporting/guide-read.md) explains the supplied website and discovery implementation.

<a id="recovery"></a>
## Preserve what can actually be recovered

A complete copy of the relevant Git objects and verified dependencies makes it possible to examine an edition again. The expected edition identity and trust material must be retained independently.

Recovery establishes what the recovered copy preserves, not the present state of its original publisher or host.

[Preserving and recovering works](supporting/guide-preserve.md) explains what to retain and what recovery checks establish.

<a id="interpretation"></a>
## Keep collection and interpretation distinct

A captured record is not automatically a reviewed account of it. The supplied conversation archiver and GFM extractor illustrate the distinction: native private records can be collected and transformed for review without being published.

[From conversations to reviewed source](supporting/guide-conversations.md) explains the boundaries of those implementations.

<a id="software"></a>
## Continue with the software

This work describes the public contracts of GuavaJam and its supplied implementations. The [software and releases guide](supporting/guide-software.md) explains how to select tools, locate exact reference and distinguish software versions from documentation editions.

The documentation is offered under the [Apache License, Version 2.0](https://www.apache.org/licenses/LICENSE-2.0). Separately distributed dependencies retain their own notices.
