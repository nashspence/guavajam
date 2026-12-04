---
title: Choose software and check its evidence
abstract: Select an exact software revision, match it to its documentation, and inspect what the retained evidence establishes.
metadata:
  type: guided workflow
  component: ["guavajam", "a-guavajam-static-website-generator", "a-chatgpt-conversation-archiver-browser-extension", "a-chatgpt-conversation-archive-gfm-extractor"]
  basis: authored
---

<a name="metadata"></a>

<a name="start"></a>

Before installing software, decide which exact source or prepared files you mean to use and which documentation applies to them. You will leave this workflow with a recorded software identity, an identified documentation edition and a clear account of what the available evidence covers. If you cannot establish those, pause before running the software.

<a name="choose"></a>

## Choose the source and keep its evidence

<a name="identity"></a>

1. Use the [distribution declarations](reference-distributions.md#versions) to identify the component you need and its required runtime. The core, website generator, browser archiver and conversation extractor are separate distributions. Record the exact component name; a shared version number does not make their tasks or permissions the same.

<a name="select-revision"></a>

2. Choose the exact source revision. A *commit ID* is the identifier for one saved Git revision. For prepared distribution files, obtain their retained `EVIDENCE.json` and use its `software.revision`. If you are examining the source behind this work, the [reference manifest](https://github.com/nashspence/guavajam/blob/530222981b600c7a7894acc335b8e75ddc4d2cfa/content/guavajam-reference.json) records that source as `origin.revision`. Review how you obtained the evidence and the source itself. A copied identifier or a metadata label does not make software trustworthy.

<a name="files"></a>

3. For prepared files, retain their names and compare their SHA-256 values with the supplied artifact records and `SHA256SUMS`. A *checksum* is a value calculated from a file’s bytes; a matching checksum helps detect a changed copy. It does not establish who supplied the expected value. Obtain that value through a source you trust. Prepared files are not necessarily an issued software release; the [release contract](contract-release.md#release) explains the distinction.

<a name="documentation"></a>

## Match the documentation to your choice

<a name="edition"></a>

4. For prepared files, find `documentation.edition` in the evidence and open that exact documentation edition. Its commit ID differs from `software.revision`: one identifies the writing and the other identifies the software. Keep the original association even if newer documentation later appears. Use [Following a publication](guide-publish.md) when you need to establish accepted history from an independently chosen publisher key.

<a name="applicability"></a>

5. Read the scope and applicability evidence. *Origin* means where the generated reference came from; *applicability* means why it still describes the selected software. These may name different revisions. A later revision needs matching declared facts, relevant behavior checks and an explicit review when its software tree differs. A matching command list alone cannot show that all behavior is unchanged. Check the retained review and test evidence for the tasks that matter to you; the [release contract](contract-release.md#origin) gives the rules.

<a name="basis"></a>

## Use the right kind of detail

<a name="authorities"></a>

6. Follow a `guided workflow` for a task and open its linked `contract element` when you need exact details. These are the two `type` values used by this software documentation. A document with `basis: generated` contains declarations extracted from the software’s own definitions, such as accepted command arguments. Within that scope, those declarations take precedence over an authored example. `basis: authored` identifies written explanation, including workflow guidance and behavioral contracts. The `version` field names a component version where one applies; the manifest gives the exact source identity. Neither basis label proves that a promise is true. The implementation and its executable tests supply evidence about behavior.

<a name="custody"></a>

The reference checker compares the complete generated file set with trusted software, including the recorded file bytes. Release qualification also checks the selected documentation’s accepted history. These checks have narrower purposes than deciding whether the software is suitable for your work. Keep your own requirements and observations beside the supplied evidence.

<a name="operation"></a>

Once you have selected and reviewed the exact software, continue with [installation](guide-install.md), [returning to installed tools](guide-resume.md), or [adding an optional tool](guide-tools.md). The [configuration contract](contract-configuration.md) and [distribution declarations](reference-distributions.md) provide the settings and package details used by those workflows.
