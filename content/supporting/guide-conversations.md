---
title: "Conversation records"
abstract: "Choose branches from a native conversation archive and prepare separate files for review."
metadata:
  type: guided workflow
  component: a-chatgpt-conversation-archive-gfm-extractor
  basis: authored
  os: ubuntu 24.04
  architecture: x86-64
  shell: bash
---

<a name="metadata"></a>

<a name="capture"></a>

Prepare a conversation record for review without changing its original archive. A conversation may contain alternate responses, sensitive context and gaps. This example extracts the selected branch, then an earlier answer, into separate private files. It uses a *synthetic* conversation, written for this example, so its contents can be inspected.

<a name="capture-inputs"></a>

Use the example's [native archive](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/conversations/captures/happy.zip) and retain the original ZIP outside Git. The [recording](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/conversations/receipt.json) identifies its exact bytes. The built browser extension produced this ZIP using supplied test responses. The [recording program](https://github.com/nashspence/guavajam/blob/2ba6730bc64a1bea2b0a9a628f614a6ad6303610/tests/repository/workflow_conversations.py) records how that input and the review results were checked. The [capture contract](contract-capture.md) explains the archive's contents and the browser extension's limits. [Distribution declarations](reference-distributions.md) give its browser requirements and permissions.

<a name="select"></a>

## Choose what to review

<a name="environment"></a>

Use [Optional tools](guide-tools.md) to install the conversation extractor, then stay in that tool shell. Enter the archive's absolute path below. `mktemp` creates a private review directory outside the source checkout. Keep the printed path; the new files will be written there.

<a name="list"></a>

```sh
read -r -p 'Private archive path: ' ARCHIVE
umask 077
REVIEW=$(mktemp -d)
printf '%s\n' "$REVIEW"
a-chatgpt-conversation-archive-gfm-extractor "$ARCHIVE" --list
```

<a name="selection"></a>

The listing identifies `12345678-1234-1234-1234-123456789abc`, titled `Synthetic capture qualification`. Enter that ID at the next prompt. The archive is a *graph*, a record of messages and their connections. Its `current_node` selects the answer named `a2`; the default extraction follows that path.

<a name="extract"></a>

```sh
read -r -p 'Exact conversation ID: ' ID
a-chatgpt-conversation-archive-gfm-extractor "$ARCHIVE" --conversation "$ID" \
  --output "$REVIEW/review.md"
```

<a name="review"></a>

The command creates `review.md` and reports that review is required. *GFM* means GitHub Flavored Markdown, the text format used for this output. Read the file and compare it with the original graph, following the [extraction contract](contract-extract.md).

<a name="review-file"></a>

```sh
cat "$REVIEW/review.md"
```

<a name="review-result"></a>

The recorded file contains the original question and the regenerated answer, including its code. It omits the example's hidden context, tool output and edited branch. The assistant response retains its attribution. Those observations describe this input; an archive cannot establish that its statements are true or that the server returned every event.

<a name="earlier-input"></a>

## Inspect the earlier answer

<a name="earlier-choice"></a>

In the original graph, `a1` names the earlier answer to the same question. Enter `a1` at the next prompt. The [extractor command](reference-extractor.md#usage) uses `--tip` to select that end of a branch. A new filename keeps the first review file intact.

<a name="earlier-branch"></a>

```sh
read -r -p 'Earlier branch tip: ' TIP
a-chatgpt-conversation-archive-gfm-extractor "$ARCHIVE" --conversation "$ID" \
  --tip "$TIP" --output "$REVIEW/earlier.md"
```

<a name="earlier-review"></a>

```sh
cat "$REVIEW/earlier.md"
```

<a name="earlier-result"></a>

This file contains the original question and `Original answer.`, followed by its table. The regenerated and edited answers are absent. The recording checks that both output files are outside Git and readable only by their owner.

<a name="publish"></a>

## Keep the review separate

<a name="publish-detail"></a>

You now have the original native archive and two selected review files. Keep them private while checking attribution, omissions, links and sensitive material. This workflow ends at review. If you later choose to publish any material, [Example publication](guide-compose.md) covers source preparation and acceptance, and [Checking a publication](guide-publish.md) covers independent verification. The native archive and any credentials belong outside published source.
