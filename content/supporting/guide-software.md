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

Follow [the first-work setup](guide-compose.md#setup) to acquire the reviewed software, install each pinned dependency, and enter its dedicated tool shell. Those steps install the core. The workspace also contains optional software with its own native interfaces.

<a name="install-example"></a>

| Need | Native distribution |
| --- | --- |
| Publication, verification or recovery | [guavajam](reference-distributions.md#versions) |
| Reader views and discovery | [Static website generator](reference-generator-site.md) |
| Private conversation conversion | [GFM extractor](reference-extractor.md) |
| Native conversation capture | [Browser extension](contract-capture.md) |

<a name="explanation"></a>

To install an optional Python consumer, return to the same reviewed software checkout and use the pinned uv environment. Select the optional package with `--package` instead of the core package; its declared core dependency is installed with it. If you need both optional consumers at once, select both. A different workspace selection may remove packages not selected. Leave the dedicated core shell before using the wider workspace's Node-based build tools; the rehearsal excludes Node only within that shell. Follow the relevant native build instructions.

<a name="basis"></a>

## Read the evidence at its proper scope

<a name="authorities"></a>

Supporting documents declare Component and Basis. Native-generated documents are mechanically projected from native parsers, package metadata, validators' declared values and browser manifest. Use those reference facts in preference to authored examples and explanatory restatements for the same software. Their operational context comes from native help declarations; code and executable behavioral tests remain the authority for what actually happens. Authored documents are explanations and worked examples, not alternative executable declarations. A signature over a work does not make every interpretation correct.

<a name="custody"></a>

The generated set and its exact bytes are checked against trusted software. A Basis label alone is not proof: this work's checker verifies that native-generated files belong to the manifest's owned set and that authored files do not claim that status. Release evidence binds the selected accepted edition and actual distribution artifacts. No renderer or document taxonomy defines that authority.

<a name="operation"></a>

The [first-work journey](guide-compose.md) shows the local author-to-reader experience. [Following a publication](guide-publish.md), [assets](guide-assets.md), [reading](guide-read.md), [recovery](guide-preserve.md) and [conversation review](guide-conversations.md) apply the model to particular contexts. The [configuration and command recipes](contract-configuration.md) describe other shipped operational inputs. All examples assume the applicable native reference; do not copy commands across versions without checking it.
