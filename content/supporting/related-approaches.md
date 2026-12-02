---
title: Related approaches and design choices
abstract: Existing publishing, identification and preservation practices, and the choices GuavaJam makes within them.
metadata:
  Kind: Analysis
  Topic: [Architecture, Publication, Preservation]
  Component: guavajam
---

<a name="metadata"></a>

<a name="scope"></a>

GuavaJam draws on established practices in collaborative writing, version control, citation and digital preservation. These practices already work together in other systems. The comparisons below explain GuavaJam's choices and identify useful alternatives and complements; they do not establish a unique combination or a reliability advantage.

<a name="writing"></a>

## Writing and publishing in existing systems

<a name="manubot"></a>

[Manubot](https://doi.org/10.1371/journal.pcbi.1007128) is a close precedent. Its 2019 paper describes reviewed Git-based writing, commit-addressed manuscript versions and optional independent timestamping. The paper's own source was archived in Software Heritage. Publication and preservation through a combination of existing tools is therefore a demonstrated practice.

<a name="quarto"></a>

[Quarto manuscripts](https://quarto.org/docs/manuscripts/) can expose computational notebooks and their source, produce several reading formats and package an article with its supporting material. GuavaJam's preference for recoverable source should not be presented as something ordinary manuscript tools inherently lack.

<a name="other-workflows"></a>

[ReScience](https://rescience.github.io/write/) combines public review of code and accompanying material with repository deposition. [dokieli](https://dokie.li/) approaches author control through browser-based writing, annotation and open Web formats. These are different choices of workflow and medium, with overlapping purposes.

<a name="identity"></a>

## Identifying an object and trusting a publication

<a name="git"></a>

Git supplies the object history and signature mechanisms GuavaJam uses. Its [signature verification](https://git-scm.com/docs/git-verify-commit) and [bundle format](https://git-scm.com/docs/git-bundle) support checking commits and transferring repository objects without a live server. GuavaJam adds source conventions and a rule for recognizing accepted editions within that history.

<a name="identifiers"></a>

[Software Heritage](https://www.softwareheritage.org/mission/approach/) archives software source and uses identifiers computed from the artifacts. [Qualified SWHIDs](https://www.swhid.org/swhid-specification/v1.2/6.Qualified_identifiers/) can add context and identify fragments. [Zenodo](https://help.zenodo.org/docs/deposit/manage-versions/) provides deposited records with version-specific identifiers. These approaches distinguish particular material from a general project or work, though their identifiers and institutional roles differ.

<a name="identifier-limits"></a>

A repository identifier should not be confused with a checksum: Zenodo's [file-management policy](https://help.zenodo.org/docs/deposit/manage-files/) permits some corrections without changing a DOI. Conversely, a content-derived identifier can help verify an available object without ensuring that a copy will remain available. Citation, integrity and custody need to be considered together.

<a name="nanopublications"></a>

[Nanopublications](https://nanopub.net/docs/guidelines/) bring assertions, provenance, publication information, content-derived identifiers and signatures together. Their [trust model](https://nanopub.net/docs/handbook/trust-and-approval/) distinguishes confidence in key identity from judgments about content. The earlier [Trusty URI work](https://doi.org/10.1109/TKDE.2015.2419657) addresses verification through references to external artifacts. These are substantial precedents for connecting identity, evidence and trust.

<a name="publication-choice"></a>

GuavaJam chooses a coherent work in ordinary Git as its unit of publication. A consumer supplies publisher trust independently and checks accepted history; a citation can name an edition, document and declared passage. This is a choice of source form and publication procedure, rather than a claim to have invented verifiable publication. The precise rules are in [Publication history](contract-publication.md) and [Publisher trust and citations](contract-trust.md).

<a name="preservation"></a>

## Keeping material beyond its first tools

<a name="data"></a>

[DataLad](https://docs.datalad.org/en/maint/related.html) builds on Git and git-annex to manage versioned data, including content kept outside ordinary Git storage. Its documentation distinguishes what those underlying tools contribute from what DataLad adds. External content, distributed copies and explicit dependency management have an established history.

<a name="packaging"></a>

[BagIt](https://datatracker.ietf.org/doc/html/rfc8493) describes file packaging and integrity manifests; its security discussion places protection against active attacks, such as additional signatures, outside that specification. [OCFL](https://ocfl.io/1.1/spec/) describes an application-independent layout for versioned digital objects. Recovering material after its original software disappears is a longstanding preservation concern.

<a name="archive-choice"></a>

GuavaJam's [source archive](contract-archive.md) retains the selected edition's reachable Git history and managed dependencies, with recovery checked against an independently retained revision and publisher trust. It does not automatically capture arbitrary linked websites or the managed files required by every older edition. The [preservation guide](guide-preserve.md) describes the scope of a complete copy.

<a name="stewardship"></a>

These mechanisms support the work of custodians. They do not supply an institution, a continuing storage commitment or an automatic guarantee of future access. Repository deposition and other preservation arrangements can remain valuable alongside GuavaJam.

<a name="choice"></a>

## Why choose GuavaJam's conventions?

<a name="agreement"></a>

GuavaJam is a fit for a work whose authors want to keep source and publication history in Git while sharing explicit rules for acceptance, independent verification, managed files, citation and recovery. Its supplied tools implement those rules across preparation, publication and reading. The boundaries keep a website or index from acquiring publisher authority, and keep private asset custody separate from authorization for public delivery.

<a name="alternatives"></a>

An author may instead prefer an established manuscript workflow, an institutional repository, or a combination adapted to the work. The evidence here supports taking those choices seriously. It does not establish that GuavaJam is simpler, more reliable or more durable than every alternative.

<a name="relationship"></a>

The systems discussed here are precedents and comparisons. Mentioning them does not imply that GuavaJam implements their formats or has qualified an integration with them. The [manuscript](../manuscript.md) presents GuavaJam's own account; [Software and releases](guide-software.md) identifies the contracts, implementations and evidence applicable to particular software.
