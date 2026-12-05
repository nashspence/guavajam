---
title: "Conversation records"
abstract: "Two selected branches from a retained native conversation archive."
metadata:
  type: workflow
  component: a-chatgpt-conversation-archive-gfm-extractor
  basis: authored
  architecture: "x86-64"
  os: "ubuntu 24.04"
  shell: "dash"
---

<a name="metadata"></a>

<a name="capture"></a>

I used a coding agent to extract two branches from a retained conversation archive without changing the original. The conversation was *synthetic*, written for this example, rather than a live-service record.

<a name="capture-inputs"></a>

The [native archive](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/conversations/captures/happy.zip) was produced by the built browser extension using supplied test responses. The [record](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/conversations/receipt.json) identifies its exact bytes. The [recording program](https://github.com/nashspence/guavajam/blob/e85a5703572120469f86bda6f99217dce0b68080/tests/repository/workflow_conversations.py) checked the input and extracted files. The [capture spec](contract-capture.md) and [distribution declarations](reference-distributions.md) describe the browser extension's limits and requirements.

<a name="select"></a>

## Selected branch

<a name="environment"></a>

The exercise used the conversation extractor described in [Optional tools](guide-tools.md). The archive's absolute path was supplied; `mktemp` created a private directory outside the source checkout.

<a name="list"></a>

1. I supplied the archive and listed its conversations.

   ```sh
   printf '%s' 'Private archive path: ' >&2
   IFS= read -r ARCHIVE
   umask 077
   REVIEW=$(mktemp -d)
   printf '%s\n' "$REVIEW"
   a-chatgpt-conversation-archive-gfm-extractor "$ARCHIVE" --list
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/conversations/receipt.json)).

   Standard output excerpt:

   > ```text
   > /tmp/tmp.P7t3j9auJQ
   > ["12345678-1234-1234-1234-123456789abc", "Synthetic capture qualification"]
   > ```

   Standard error excerpt:

   > ```text
   > Private archive path:
   > ```

<a name="selection"></a>

The listing identified `12345678-1234-1234-1234-123456789abc`, titled `Synthetic capture qualification`. The archive was a *graph*, a record of messages and their connections. Its `current_node` selected the answer named `a2`.

<a name="extract"></a>

2. I extracted the selected branch into a new private file.

   ```sh
   printf '%s' 'Exact conversation ID: ' >&2
   IFS= read -r ID
   a-chatgpt-conversation-archive-gfm-extractor "$ARCHIVE" --conversation "$ID" \
     --output "$REVIEW/review.md"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/conversations/receipt.json)).

   Standard error excerpt:

   > ```text
   > Exact conversation ID: Review required; GFM diagnostics: {"markdown-normalized-to-gfm": 1, "selection-omissions": 1}
   > ```

<a name="review"></a>

The command created `review.md` and reported that review was required. *GFM* means GitHub Flavored Markdown, the format of the output. The [extraction spec](contract-extract.md) describes the selection.

<a name="review-file"></a>

3. I read the selected branch file.

   ```sh
   cat "$REVIEW/review.md"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/conversations/receipt.json)).

   Standard output excerpt:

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
   > ...
   > > print("fixture")
   > > ```
   >
   > — Unidentified AI model
   > ````

<a name="review-result"></a>

The file contained the original question and regenerated answer, including its code. It omitted the example's hidden context, tool output and edited branch. The assistant response retained its attribution. The archive does not establish the truth of its statements or completeness of the server's response.

<a name="earlier-input"></a>

## Earlier answer

<a name="earlier-choice"></a>

The graph named the earlier answer `a1`. The [extractor command](reference-extractor.md#usage) uses `--tip` to select a branch end. The new filename left the first review file intact.

<a name="earlier-branch"></a>

1. I extracted the earlier answer into a separate file.

   ```sh
   printf '%s' 'Earlier branch tip: ' >&2
   IFS= read -r TIP
   a-chatgpt-conversation-archive-gfm-extractor "$ARCHIVE" --conversation "$ID" \
     --tip "$TIP" --output "$REVIEW/earlier.md"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/conversations/receipt.json)).

   Standard error excerpt:

   > ```text
   > Earlier branch tip: Review required; GFM diagnostics: {"markdown-normalized-to-gfm": 1, "selection-omissions": 1}
   > ```

<a name="earlier-review"></a>

2. I read the earlier branch file.

   ```sh
   cat "$REVIEW/earlier.md"
   ```

   Observed exit code `0` ([recorded command and streams](https://github.com/nashspence/guavajam/blob/d7ed13419fcc6aae9c2c86a4433b41c003c5b240/review/workflows/conversations/receipt.json)).

   Standard output excerpt:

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
   > ...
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
