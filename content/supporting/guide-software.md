---
title: Software and evidence
abstract: "A recorded comparison of software source, documentation and evidence."
metadata:
  type: workflow
  component: ["guavajam", "a-guavajam-static-website-generator", "a-chatgpt-conversation-archiver-browser-extension", "a-chatgpt-conversation-archive-gfm-extractor"]
  basis: authored
  os: ubuntu 24.04
  architecture: x86-64
  shell: bash
---

<a name="metadata"></a>

<a name="start"></a>

I used a coding agent to compare a selected source revision with an earlier documentation edition and its generated specifications. The [record](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/publication/receipt.json) retains the selected identities, file checks and conclusions. These identities describe that exercise, not the edition containing this account.

<a name="choose"></a>

## Software source

<a name="identity"></a>

1. I selected `guavajam` from the [distribution declarations](reference-distributions.md#versions). The recorded Python requirement was `>=3.12,<3.13`, and the version was `0.1.0`. The generator, archiver and extractor were separate distributions.

<a name="select-revision"></a>

2. The [selected software revision](https://github.com/nashspence/guavajam/tree/2ba6730bc64a1bea2b0a9a628f614a6ad6303610) was `2ba6730bc64a1bea2b0a9a628f614a6ad6303610`. A *commit ID* identifies one saved Git revision. This identity does not establish trust.

<a name="files"></a>

3. I associated the selection with the [documentation edition](https://github.com/nashspence/guavajam/tree/ade7db498d365e3a21fff2ad3d59c22a1b190994), `ade7db498d365e3a21fff2ad3d59c22a1b190994`. The exercise used a source checkout, not prepared distribution files. [Release evidence](contract-release.md#release) describes the records for those files.

<a name="documentation"></a>

## Documentation and origin

<a name="edition"></a>

4. I compared the [reference manifest](https://github.com/nashspence/guavajam/blob/ade7db498d365e3a21fff2ad3d59c22a1b190994/content/guavajam-reference.json) with the selected software. The agent checked all 27 generated documents against the retained file hashes and compared the native declarations. The selected revision differed in workflow checks and the container installation path; its program sources, package definitions and dependency locks were unchanged.

<a name="applicability"></a>

5. The record distinguished *origin*, the source of generated declarations, from *applicability*, the basis for describing a selected revision. The [earlier verification run](https://github.com/nashspence/guavajam/actions/runs/47222778475) covered the retained runtime; the new workflow records covered the selected revision. The [release specification](contract-release.md#origin) describes the applicability rules.

<a name="basis"></a>

## Observations and declarations

<a name="authorities"></a>

6. I associated the observed [Example publication](guide-compose.md) with the [publication-check declaration](reference-command-publication-check.md). The workflow records use of the software; the specification states accepted command arguments. In this edition `type` distinguishes the two, and `basis` distinguishes authored text from generated declarations. Neither field establishes the truth of the text. The manifest records the source identity.

<a name="custody"></a>

The record retains the software ID, documentation ID and checks together. [Checking a publication](guide-publish.md) records signature and history checks with a separately retained example key.

<a name="operation"></a>

Related records: [Installation](guide-install.md), [Session setup](guide-resume.md) and [Optional tools](guide-tools.md). The [configuration specification](contract-configuration.md) and [distribution declarations](reference-distributions.md) describe the settings and packages.
