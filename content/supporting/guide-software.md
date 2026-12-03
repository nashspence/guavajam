---
title: "Software, reference and release evidence"
abstract: "Select applicable software, prepare the tools, and distinguish native-generated declarations from authored explanation."
metadata:
  Component: ["guavajam","a-guavajam-static-website-generator","a-chatgpt-conversation-archiver-browser-extension","a-chatgpt-conversation-archive-gfm-extractor"]
  Basis: Authored
---

<a name="metadata"></a>



<a name="choose"></a>

## Begin with the software you intend to use

<a name="components"></a>

The core owns source and publication conventions. The optional generator consumes those conventions to build derived views; the extractor consumes them for private review. The browser archiver is independently distributed. The [native software distribution reference](reference-distributions.md#versions) states the coordinated version and runtime requirements. Use the corresponding documentation edition, not a moving latest page.

<a name="identity"></a>

For an issued release, retain its evidence identifying the actual software revision, artifacts and accepted documentation edition. For the software described by this work, the [reference manifest in the manuscript](../manuscript.md#software) records the exact generation origin, tool versions and generated file hashes. A software version, format identifier and edition commit identify different things. The [release evidence contract](contract-release.md) describes applicability to later code.

<a name="install"></a>

## Prepare a reviewed checkout

<a name="prerequisite"></a>

Start with [the first-work setup](guide-compose.md#setup). It installs the Ubuntu prerequisites, acquires the exact reviewed checkout and enters a dedicated shell with the pinned core tools. Stop at [the tool environment](guide-compose.md#check-tools) if you only need the software; no sample work is required.

<a name="software-observations"></a>

Quoted output comes from the same [clean Ubuntu rehearsal](https://github.com/nashspence/guavajam/actions/runs/47042854331). Angle brackets replace varying paths and commit identities; `...` marks omitted text. A silent operation or prompt is described in ordinary prose.

<a name="resume"></a>

### Return to an existing setup

<a name="resume-start"></a>

If you kept `SETUP` after leaving the two shells, open a fresh Bash session and supply the exact setup directory and reviewed software SHA. These values come from the original setup and your retained evidence.

<a name="resume-shell"></a>

```sh
bash --noprofile --norc
```

<a name="resume-shell-result"></a>

A fresh Bash prompt appears.

<a name="resume-input"></a>

```sh
read -r -p 'Existing setup directory (absolute path): ' SETUP
read -r -p 'Exact reviewed software commit SHA: ' CODE
SOFTWARE="$SETUP/guavajam"
cd "$SOFTWARE"
git rev-parse HEAD
```

<a name="resume-commit-output"></a>

> ```text
> <CODE>
> ```

<a name="resume-input-result"></a>

Enter your saved setup directory and full commit at the prompts. The displayed identity must equal `CODE`; if not, stop.

<a name="resume-env-intro"></a>

Restore the isolated mise directories and command path, then enter the pinned shell:

<a name="resume-env"></a>

```sh
export MISE_DATA_DIR="$SETUP/mise/data"
export MISE_CONFIG_DIR="$SETUP/mise/config"
export MISE_CACHE_DIR="$SETUP/mise/cache"
export MISE_STATE_DIR="$SETUP/mise/state"
export MISE_DISABLE_TOOLS=node
export CODE SOFTWARE SETUP
export PATH="$SETUP/bin:$SOFTWARE/.venv/bin:$PATH"
mise exec -- bash --noprofile --norc
```

<a name="resume-env-result"></a>

A new Bash prompt appears with the isolated mise directories and pinned tools.

<a name="resume-check"></a>

Repeat the [tool checks](guide-compose.md#check-tools) to confirm the installed versions and entry point. This restores software context, not your previous work or reader paths; each guide establishes those separately.

<a name="optional-components"></a>

### Choose optional implementations

<a name="install-example"></a>

| Need | Native distribution |
| --- | --- |
| Publication, verification or recovery | [guavajam](reference-distributions.md#versions) |
| Reader views and discovery | [Static website generator](reference-generator-site.md) |
| Private conversation conversion | [GFM extractor](reference-extractor.md) |
| Native conversation capture | [Browser extension](contract-capture.md) |

<a name="explanation"></a>

Inside the pinned tool shell, return to the reviewed software checkout. Select only the packages you need; these commands are alternatives, not successive mandatory steps. uv may remove unselected workspace packages.

<a name="optional-cwd"></a>

```sh
cd "$SOFTWARE"
```

<a name="optional-cwd-result"></a>

No terminal output. The current directory is the reviewed checkout.

<a name="install-generator"></a>

**Website generator.** Retain the core and add the reader implementation:

<a name="generator-command"></a>

```sh
mise exec -- uv sync --locked --package guavajam \
  --package a-guavajam-static-website-generator --no-dev
```

<a name="generator-install-output"></a>

> ```text
> ...
>  + a-guavajam-static-website-generator==0.1.0 (from file://<SOFTWARE>/some-implementations/a-guavajam-static-website-generator)
> ```

<a name="generator-check"></a>

```sh
command -v a-guavajam-static-website-generator
a-guavajam-static-website-generator site --help
```

<a name="generator-help-output"></a>

> ```text
> <SOFTWARE>/.venv/bin/a-guavajam-static-website-generator
> usage: a-guavajam-static-website-generator [-h] --repo REPO [--ref REF]
> ...
> ```

<a name="generator-result"></a>

The first line must identify the executable under `SOFTWARE/.venv/bin`. The help begins with the native site command's usage. Continue with [Reading and discovering works](guide-read.md).

<a name="install-extractor"></a>

**GFM extractor.** Retain the core and add the private conversation converter:

<a name="extractor-command"></a>

```sh
mise exec -- uv sync --locked --package guavajam \
  --package a-chatgpt-conversation-archive-gfm-extractor --no-dev
```

<a name="extractor-install-output"></a>

> ```text
> ...
>  + a-chatgpt-conversation-archive-gfm-extractor==0.1.0 (from file://<SOFTWARE>/some-implementations/a-chatgpt-conversation-archive-gfm-extractor)
> ```

<a name="extractor-check"></a>

```sh
command -v a-chatgpt-conversation-archive-gfm-extractor
a-chatgpt-conversation-archive-gfm-extractor --help
```

<a name="extractor-help-output"></a>

> ```text
> <SOFTWARE>/.venv/bin/a-chatgpt-conversation-archive-gfm-extractor
> usage: a-chatgpt-conversation-archive-gfm-extractor [-h]
> ...
> ```

<a name="extractor-result"></a>

The path must be in the same checkout's virtual environment; the help describes input and output options. Continue with [From conversations to reviewed source](guide-conversations.md).

<a name="both-consumers"></a>

If you need both optional Python implementations, select all three packages in one sync so uv retains them:

<a name="both-command"></a>

```sh
mise exec -- uv sync --locked --package guavajam \
  --package a-guavajam-static-website-generator \
  --package a-chatgpt-conversation-archive-gfm-extractor --no-dev
```

<a name="both-install-output"></a>

> ```text
> ...
>  + a-guavajam-static-website-generator==0.1.0 (from file://<SOFTWARE>/some-implementations/a-guavajam-static-website-generator)
> ```

<a name="both-install-result"></a>

The rehearsal already had the extractor installed. Your sync may add both packages or report no changes.

<a name="both-check"></a>

```sh
command -v a-guavajam-static-website-generator
command -v a-chatgpt-conversation-archive-gfm-extractor
```

<a name="both-paths-output"></a>

> ```text
> <SOFTWARE>/.venv/bin/a-guavajam-static-website-generator
> <SOFTWARE>/.venv/bin/a-chatgpt-conversation-archive-gfm-extractor
> ```

<a name="browser-setup"></a>

The browser archiver is an independent build or distribution, not an optional Python package. Follow its [native capture contract](contract-capture.md); the core rehearsal deliberately excluded Node and does not build the extension.

<a name="basis"></a>

## Read the evidence at its proper scope

<a name="authorities"></a>

Supporting documents declare Component and Basis. Native-generated documents are mechanically projected from native parsers, package metadata, validators' declared values and browser manifest. Use those reference facts in preference to authored examples and explanatory restatements for the same software. Their operational context comes from native help declarations; code and executable behavioral tests remain the authority for what actually happens. Authored documents are explanations and worked examples, not alternative executable declarations. A signature over a work does not make every interpretation correct.

<a name="custody"></a>

The generated set and its exact bytes are checked against trusted software. A Basis label alone is not proof: this work's checker verifies that native-generated files belong to the manifest's owned set and that authored files do not claim that status. Release evidence binds the selected accepted edition and actual distribution artifacts. No renderer or document taxonomy defines that authority.

<a name="operation"></a>

The [first-work journey](guide-compose.md) shows the local author-to-reader experience. [Following a publication](guide-publish.md), [assets](guide-assets.md), [reading](guide-read.md), [recovery](guide-preserve.md) and [conversation review](guide-conversations.md) apply the model to particular contexts. The [configuration and command recipes](contract-configuration.md) describe other shipped operational inputs. All examples assume the applicable native reference; do not copy commands across versions without checking it.
