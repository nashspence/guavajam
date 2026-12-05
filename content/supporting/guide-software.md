---
title: Software and evidence
abstract: "A recorded comparison of software source, documentation and evidence."
metadata:
  type: workflow
  component: ["guavajam", "a-guavajam-static-website-generator", "a-chatgpt-conversation-archiver-browser-extension", "a-chatgpt-conversation-archive-gfm-extractor"]
  basis: authored
  architecture: "x86-64"
  os: "ubuntu 24.04"
  shell: "dash"
---

<a name="metadata"></a>

<a name="start"></a>

I used a coding agent to compare a selected source revision with an earlier documentation edition and its generated specs. The [record](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/publication/receipt.json) retains the selected identities, file checks and conclusions. These identities describe that exercise, not the edition containing this account.

<a name="choose"></a>

## Software source

<a name="identity"></a>

1. I selected `guavajam` from the [distribution declarations](reference-distributions.md#versions). The recorded Python requirement was `>=3.12,<3.13`, and the version was `0.1.0`. The generator, archiver and extractor were separate distributions.

<a name="select-revision"></a>

2. I selected software revision [`e85a5703572120469f86bda6f99217dce0b68080`](https://github.com/nashspence/guavajam/tree/e85a5703572120469f86bda6f99217dce0b68080). The fresh receipts identify its exact tree. A commit ID identifies one saved revision; it does not establish trust.

<a name="files"></a>

3. I associated the selection with the [documentation edition](https://github.com/nashspence/guavajam/tree/ade7db498d365e3a21fff2ad3d59c22a1b190994), `ade7db498d365e3a21fff2ad3d59c22a1b190994`. The exercise used a source checkout, not prepared distribution files. [Release evidence](contract-release.md#release) describes the records for those files.

<a name="documentation"></a>

## Documentation and origin

<a name="edition"></a>

4. I compared the earlier edition’s [reference manifest](https://github.com/nashspence/guavajam/blob/ade7db498d365e3a21fff2ad3d59c22a1b190994/content/guavajam-reference.json) with the selected GuavaJam component. The receipt retains the earlier origin and all 27 owned-file checks. Its explicit review covers workflow qualification and optional-generator presentation changes; core runtime source, package definitions, dependency locks and generated native facts were unchanged. The generated specs in this new edition were independently regenerated from `e85a5703572120469f86bda6f99217dce0b68080`.

<a name="applicability"></a>

5. I distinguished the earlier generated origin from applicability to the selected component. The [fresh workflow run](https://github.com/nashspence/guavajam/actions/runs/47464835927) records the observed tasks at `e85a5703572120469f86bda6f99217dce0b68080`; the [main package qualification](https://github.com/nashspence/guavajam/actions/runs/47464835847) qualifies that same software. The [release spec](contract-release.md#origin) describes origin and applicability. The earlier documentation comparison and this new edition’s origin are separate records.

<a name="basis"></a>

## Observations and declarations

<a name="authorities"></a>

6. I associated the observed [Example publication](guide-compose.md) with the [publication-check declaration](reference-command-publication-check.md). The workflow records use of the software; the spec states accepted command arguments. In this edition `type` distinguishes the two, and `basis` distinguishes authored text from generated declarations. Neither field establishes the truth of the text. The manifest records the source identity.

<a name="custody"></a>

The record retains the software ID, documentation ID and checks together. [Checking a publication](guide-publish.md) records signature and history checks with a separately retained example key.

<a name="operation"></a>

Related records: [Installation](guide-install.md), [Session setup](guide-resume.md) and [Optional tools](guide-tools.md). The [configuration spec](contract-configuration.md) and [distribution declarations](reference-distributions.md) describe the settings and packages.
