---
title: "Conversation records"
abstract: "Two selected branches from a retained native conversation archive."
metadata:
  type: workflow
  component: a-chatgpt-conversation-archive-gfm-extractor
  basis: authored
  os: ubuntu 24.04
  architecture: x86-64
  shell: bash
---

<a name="metadata"></a>

<a name="capture"></a>

I used a coding agent to extract two branches from a retained conversation archive without changing the original. The conversation was *synthetic*, written for this example, rather than a live-service record.

<a name="capture-inputs"></a>

The [native archive](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/conversations/captures/happy.zip) was produced by the built browser extension using supplied test responses. The [record](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/conversations/receipt.json) identifies its exact bytes. The [recording program](https://github.com/nashspence/guavajam/blob/2ba6730bc64a1bea2b0a9a628f614a6ad6303610/tests/repository/workflow_conversations.py) checked the input and extracted files. The [capture specification](contract-capture.md) and [distribution declarations](reference-distributions.md) describe the browser extension's limits and requirements.

<a name="select"></a>

## Selected branch

<a name="environment"></a>

The exercise used the conversation extractor described in [Optional tools](guide-tools.md). The archive's absolute path was supplied; `mktemp` created a private directory outside the source checkout.

<a name="list"></a>

1. I supplied the archive and listed its conversations.

   Command:

   ```bash
   read -r -p 'Private archive path: ' ARCHIVE
   umask 077
   REVIEW=$(mktemp -d)
   printf '%s\n' "$REVIEW"
   a-chatgpt-conversation-archive-gfm-extractor "$ARCHIVE" --list
   ```

   Observed exit code `0` ([recorded run](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/conversations/receipt.json)):

   Standard output:

   > ```text
   > /tmp/tmp.xiQwNZIRFL
   > ["12345678-1234-1234-1234-123456789abc", "Synthetic capture qualification"]
   > ```

<a name="selection"></a>

The listing identified `12345678-1234-1234-1234-123456789abc`, titled `Synthetic capture qualification`. The archive was a *graph*, a record of messages and their connections. Its `current_node` selected the answer named `a2`.

<a name="extract"></a>

2. I extracted the selected branch into a new private file.

   Command:

   ```bash
   read -r -p 'Exact conversation ID: ' ID
   a-chatgpt-conversation-archive-gfm-extractor "$ARCHIVE" --conversation "$ID" \
     --output "$REVIEW/review.md"
   ```

   Observed exit code `0` ([recorded run](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/conversations/receipt.json)):

   Standard error:

   > ```text
   > Review required; GFM diagnostics: {"markdown-normalized-to-gfm": 1, "selection-omissions": 1}
   > ```

<a name="review"></a>

The command created `review.md` and reported that review was required. *GFM* means GitHub Flavored Markdown, the format of the output. The [extraction specification](contract-extract.md) describes the selection.

<a name="review-file"></a>

3. I read the selected branch file.

   Command:

   ```bash
   cat "$REVIEW/review.md"
   ```

   Observed exit code `0` ([recorded run](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/conversations/receipt.json)):

   Standard output:

   > ````text
   > ---
   > title: Synthetic capture qualification
   > ---
   >
   >
   > <a name="scope-doc-ae1908d5eef6b8c28eabe4fa8de4651e385766446731b918a3dfdaeaed5ece16"></a>
   >
   > Selected user and assistant text from one branch of a ChatGPT capture/export; this document does not establish conversation completeness. Other branches, hidden messages, internal reasoning, tool traffic and attachments are omitted. Unsupported content in included messages is marked inline.
   >
   > <a name="m-0bfe935e70c321c7ca3afc75ce0d0ca2f98b5422e008bb31c00c6d7f1f1c0ad6"></a>
   >
   > Original question: use **bold**, a table, and mathematics.
   >
   > <a name="m-2c3a4249d77070058649dbd822dcaf7957586fce428cfb2ca88b94741eda8b07" data-guavajam-speaker="assistant"></a>
   >
   > >
   > > <a name="b-2c3a4249d77070058649dbd822dcaf7957586fce428cfb2ca88b94741eda8b07-9b7273a0a40b016be818f090aa1dd2cde8852672b6363cb377be093560b3cbcb-1"></a>
   > >
   > > Regenerated answer. $x^2$
   > >
   > > <a name="b-2c3a4249d77070058649dbd822dcaf7957586fce428cfb2ca88b94741eda8b07-731539b4187a05a601e9f0efb9be388ca7f454adc8b523dff1bca7784cf15902-1"></a>
   > >
   > > ``` python
   > > print("fixture")
   > > ```
   >
   > — Unidentified AI model
   > ````

<a name="review-result"></a>

The file contained the original question and regenerated answer, including its code. It omitted the example's hidden context, tool output and edited branch. The assistant response retained its attribution. The archive does not establish the truth of its statements or completeness of the server's response.

<a name="earlier-input"></a>

## Earlier branch

<a name="earlier-choice"></a>

The graph named the earlier answer `a1`. The [extractor command](reference-extractor.md#usage) uses `--tip` to select a branch end. The new filename left the first review file intact.

<a name="earlier-branch"></a>

4. I extracted the earlier answer into a separate file.

   Command:

   ```bash
   read -r -p 'Earlier branch tip: ' TIP
   a-chatgpt-conversation-archive-gfm-extractor "$ARCHIVE" --conversation "$ID" \
     --tip "$TIP" --output "$REVIEW/earlier.md"
   ```

   Observed exit code `0` ([recorded run](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/conversations/receipt.json)):

   Standard error:

   > ```text
   > Review required; GFM diagnostics: {"markdown-normalized-to-gfm": 1, "selection-omissions": 1}
   > ```

<a name="earlier-review"></a>

5. I read the earlier branch file.

   Command:

   ```bash
   cat "$REVIEW/earlier.md"
   ```

   Observed exit code `0` ([recorded run](https://github.com/nashspence/guavajam/blob/2967eeeb613671234b16c9d7c74fd2392085ab65/review/workflows/conversations/receipt.json)):

   Standard output:

   > ```text
   > ---
   > title: Synthetic capture qualification
   > ---
   >
   >
   > <a name="scope-doc-ae1908d5eef6b8c28eabe4fa8de4651e385766446731b918a3dfdaeaed5ece16"></a>
   >
   > Selected user and assistant text from one branch of a ChatGPT capture/export; this document does not establish conversation completeness. Other branches, hidden messages, internal reasoning, tool traffic and attachments are omitted. Unsupported content in included messages is marked inline.
   >
   > <a name="m-0bfe935e70c321c7ca3afc75ce0d0ca2f98b5422e008bb31c00c6d7f1f1c0ad6"></a>
   >
   > Original question: use **bold**, a table, and mathematics.
   >
   > <a name="m-f55ff16f66f43360266b95db6f8fec01d76031054306ae4a4b380598f6cfd114" data-guavajam-speaker="assistant"></a>
   >
   > >
   > > <a name="b-f55ff16f66f43360266b95db6f8fec01d76031054306ae4a4b380598f6cfd114-8ee9b5385850e9b19394f129d505f4a95d0b889182157b06c4a2626e3db65652-1"></a>
   > >
   > > Original answer.
   > >
   > > <a name="b-f55ff16f66f43360266b95db6f8fec01d76031054306ae4a4b380598f6cfd114-01134d854c9cfc9adacc81e387de5b4c9bb6b984ca5765802d8135bbeac69676-1"></a>
   > >
   > > | A | B |
   > > | --- | --- |
   > > | 1 | 2 |
   >
   > — Unidentified AI model
   > ```

<a name="earlier-result"></a>

The file contained the original question and `Original answer.`, followed by its table. The regenerated and edited answers were absent. Both review files were outside Git and readable only by their owner.

<a name="publish"></a>

## Review files

<a name="publish-detail"></a>

The exercise ended with the original native archive and two private review files. No material was published. [Example publication](guide-compose.md) records source preparation and acceptance, and [Checking a publication](guide-publish.md) records independent verification.
