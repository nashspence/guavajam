---
title: Software and evidence
abstract: Follow one source-selection example and check its relationship to the retained documentation.
metadata:
  type: guided workflow
  component: ["guavajam", "a-guavajam-static-website-generator", "a-chatgpt-conversation-archiver-browser-extension", "a-chatgpt-conversation-archive-gfm-extractor"]
  basis: authored
  os: ubuntu 24.04
  architecture: x86-64
  shell: bash
---

<a name="metadata"></a>

<a name="start"></a>

Follow one source-selection example before installing the software. The example selects the core GuavaJam package from an exact source revision and checks which documentation describes it. The [workflow record](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/publication/receipt.json) retains the selected identities, file checks and conclusions.

<a name="choose"></a>

## Choose the source and keep its evidence

<a name="identity"></a>

1. Open the [distribution declarations](reference-distributions.md#versions) and find `guavajam`. This is the core package used in the example. Its Python requirement is `>=3.12,<3.13`. The website generator, browser archiver and conversation extractor are separate distributions; a shared version number does not make their tasks or permissions the same.

<a name="select-revision"></a>

2. Open the [selected software revision](https://github.com/nashspence/guavajam/tree/2ba6730bc64a1bea2b0a9a628f614a6ad6303610). A *commit ID* identifies one saved Git revision. Retain its full ID if you choose to install this example's software. Read the source and consider how you obtained it; an identifier alone does not make software trustworthy.

<a name="files"></a>

3. Keep the [selected documentation edition](https://github.com/nashspence/guavajam/tree/ade7db498d365e3a21fff2ad3d59c22a1b190994) with that choice. The software and documentation have different commit IDs because they identify different source trees. This example uses a source checkout. [Release evidence](contract-release.md#release) describes the separate records for prepared distribution files.

<a name="documentation"></a>

## Match the documentation to your choice

<a name="edition"></a>

4. Open that edition's [reference manifest](https://github.com/nashspence/guavajam/blob/ade7db498d365e3a21fff2ad3d59c22a1b190994/content/guavajam-reference.json). The `origin` fields identify the software used to generate its declarations. The selected software adds workflow checks and corrects the container's installation path so its installed commands can run. The record lists those changes and checks that the program source, package definitions, saved dependency versions and generated declarations remain unchanged. It also checks the bytes of all 27 generated documents.

<a name="applicability"></a>

5. Read the scope of the evidence. *Origin* means where the generated reference came from; *applicability* means why it describes the selected software. Here the software trees differ, so the record includes the comparison and a review of the changes. The [earlier verification run](https://github.com/nashspence/guavajam/actions/runs/47222778475) covers the retained runtime; the linked workflow records exercise the selected revision. Read the results for the tasks you are considering. Passing tests do not establish that the software is a good fit for you. The [release contract](contract-release.md#origin) gives the applicability rules.

<a name="basis"></a>

## Use the right kind of detail

<a name="authorities"></a>

6. Compare [Example publication](guide-compose.md) with the [publication-check declaration](reference-command-publication-check.md). The workflow records a completed use of the software. The contract element describes the accepted command arguments. Their `type` fields identify those roles; `basis: authored` identifies written guidance, while `basis: generated` identifies declarations extracted from the software. Neither label proves the contents true. The `version` field names a component version where one applies; the manifest supplies the exact source identity.

<a name="custody"></a>

Keep the selected software ID, documentation ID and evidence together. [Checking a publication](guide-publish.md) exercises signature and history checks with an independently chosen example key. Those checks answer a different question from whether the software is suitable for your work.

<a name="operation"></a>

Once you have selected and reviewed the exact software, continue with [installation](guide-install.md), [returning to installed tools](guide-resume.md), or [adding an optional tool](guide-tools.md). The [configuration contract](contract-configuration.md) and [distribution declarations](reference-distributions.md) provide the settings and package details used by those workflows.
