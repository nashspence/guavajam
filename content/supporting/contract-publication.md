---
title: "Publication history and continuity"
abstract: "How the selected Git history establishes editions, and the conditions under which a consumer rejects changed history."
metadata:
  type: contract element
  component: "guavajam"
  basis: authored
---

<a name="metadata"></a>

<a name="purpose"></a>

An *edition* is an accepted version of a work. Git records changes as *commits*. When histories join, the *first parent* is the preceding commit on the history being continued; following first parents gives the publication sequence used here. Follow [Create your first work](guide-compose.md) or [Follow a publication](guide-publish.md) to see this in use.

<a name="authority"></a>

## Accepted history

<a name="selection"></a>

Ordinary public discovery selects refs/heads/guavajam. Explicit local ref or exact SHA selection is available for deliberate inspection. Use complete unmodified first-parent history. A change to the committed content tree identifies a candidate edition; a change outside content does not. Each candidate must have a trusted signature and valid source. Deletion of the work, invalid signature or invalid source fails discovery rather than silently skipping a candidate.

<a name="merge"></a>

A signed merge accepts its integrated content once, relative to its first parent. A fast-forward may accept several signed content changes. An independently valid signed draft outside the selected first-parent chain is not an accepted edition. The commit's signed message describes its change; the signed committer date is a claimed publication date, not independent proof of time.

<a name="continuity"></a>

## Retaining history

<a name="rule"></a>

A retained previous tip must still occur on the selected first-parent chain and the exact previously accepted ordered edition records must remain its prefix. Mere graph ancestry is insufficient: a merge can put an old tip on a second parent. A missing public ref is a failure even if cached objects exist. An unchanged-content tip can advance the checkpoint without creating an edition.

<a name="boundary"></a>

Neither a tag, release, repository account, website, catalog nor candidate-provided key defines edition identity. The source tree, exact Git commit and independent consumer trust are necessary to establish the relevant claims. See [Publisher trust](contract-trust.md) and [Catalog](contract-catalog.md).

<a name="owners"></a>

Native owners: [publication protocol](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/src/guavajam/publication_protocol.py), [selected history tests](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/tests/guavajam/test_selected_publication_history.py), [incoming checks](reference-command-check-publications.md), [publication preparation](reference-command-publication-prepare.md).
