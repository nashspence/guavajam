---
title: "Configuration and command recipes"
abstract: "Installed entry points, external environment settings and shipped Make wrapper responsibilities."
metadata:
  type: contract element
  component: ["guavajam","a-guavajam-static-website-generator","a-chatgpt-conversation-archive-gfm-extractor"]
  basis: authored
---

<a name="metadata"></a>

<a name="purpose"></a>

A *configuration* supplies settings that a program needs, such as a repository address or a trust file. A *wrapper* is a short recipe that invokes another command. The tables keep those settings tied to their owners. Install GuavaJam or set up a session as described in [Installation](guide-install.md) and [Session setup](guide-resume.md) before using them.

<a name="initial"></a>

## Initialization and trust

<a name="initial-fields"></a>

| Configuration | Meaning |
| --- | --- |
| GUAVAJAM_TITLE, GUAVAJAM_AUTHOR | Work title and author |
| GUAVAJAM_LANGUAGE, GUAVAJAM_RIGHTS | Optional defaults en and all-rights-reserved |
| GUAVAJAM_REPO, GUAVAJAM_TOOL_REF | Remote repository and exact reviewed tool commit |
| GUAVAJAM_ALLOWED_SIGNERS | External allowed-signers file when supplied |
| GH_TOKEN | Explicit hosting API authentication where necessary |
| GUAVAJAM_PUBLISHER_SSH_SIGNERS | Trusted administrative SSH policy text |
| GUAVAJAM_PUBLISHER_GPG_FINGERPRINTS, GUAVAJAM_PUBLISHER_GPG_PUBLIC_KEYS | Alternative externally supplied GPG policy |
| SSH_ALLOWED_SIGNERS, TRUSTED_GPG_FINGERPRINT | External trust inputs for wrappers and update |

<a name="core-wrappers"></a>

## Publisher recipes

<a name="core-table"></a>

| Make target | Operation |
| --- | --- |
| check, check-source, check-assets | Validate tracked source and/or anonymous delivery |
| asset-credentials, image, asset-upload | Export credential template, identify bytes, stage bytes |
| assets-gc, asset-retire | Request maintenance or exact-tip retirement |
| assets-policy-plan, assets-policy-apply | Plan/apply narrow maintenance configuration |
| publication-check, publication-prepare, catalog-export | Verify exact source, qualify draft, discover accepted history |
| gateway-plan, gateway-deploy | Plan/apply gateway configuration |
| archive-export, archive-check | Export/recover exact source |
| asset-pin, assets-qualify, assets-release | Verify pins, qualify private assets, authorize delivery |

<a name="wrapper-inputs"></a>

The native [publisher recipe file](https://github.com/nashspence/guavajam/blob/22934734b68e5cb1902601f6632b62600e77c36d/src/guavajam/resources/commands.mk) owns exact bindings: FILE, REV, OUTPUT, REPO, SOURCE_REF, PREVIOUS_CATALOG, PUBLICATION_TIP, REMOTE, KEY, RETAIN_UNTIL, RETENTION_MODE, REQUIRE_RETENTION and the scoped trust/storage/maintenance settings. CLI values and wrapper defaults must agree with their native owner. See [Storage operations](contract-asset-operations.md).

<a name="optional"></a>

## Optional implementation recipes

<a name="optional-detail"></a>

The [generator Makefile](https://github.com/nashspence/guavajam/blob/22934734b68e5cb1902601f6632b62600e77c36d/some-implementations/a-guavajam-static-website-generator/Makefile) owns render, site, index, update, preview and preview-docker recipes; their inputs include REPO, REV, OUTPUT, SITE_ORIGIN, SOURCE_REF, INDEX, TRUST, REMOTE, NO_FETCH, REBUILD, PREVIEW, SERVE, PORT and independent trust. Developer setup, test and benchmark targets are operational tooling, not work source. The [extractor Makefile](https://github.com/nashspence/guavajam/blob/22934734b68e5cb1902601f6632b62600e77c36d/some-implementations/a-chatgpt-conversation-archive-gfm-extractor/Makefile) owns list and extract wrappers. See [deployment](contract-deployment.md) and [software distributions](reference-distributions.md).

<a name="search-settings"></a>

| Search setting | Meaning |
| --- | --- |
| `GUAVAJAM_SQLITE_WASM_DIR` | Directory containing the selected pinned browser runtime's `index.mjs` and `sqlite3.wasm` |
| `GUAVAJAM_REQUIRE_SEARCH` | Set to `1` to reject generation when the required search runtime is missing |

<a name="search-owner"></a>

The generator's [runtime selection](https://github.com/nashspence/guavajam/blob/56938cb6ffd227b34bf21289c4d922bab66a83a7/some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/search_index.py) owns these settings. [Browser search setup](guide-search.md) sets them in the shell used for generation; they are not declarations in the published work.
