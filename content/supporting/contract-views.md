---
title: "Reader representations and citation routes"
abstract: "Exact source downloads, edition-scoped views, navigation and replacement of derived representations."
metadata:
  type: contract element
  component: "a-guavajam-static-website-generator"
  basis: authored
---

<a name="metadata"></a>

<a name="purpose"></a>

A *representation* is one way to present a work, such as a website. The same source may have several representations. These rules keep each reader page, download and citation tied to the source it represents. Follow [Website generation and search](guide-read.md) to build and inspect one.

<a name="authority"></a>

## Derived views

<a name="identity"></a>

A view identifies a selected exact revision and actual document source. A single-edition render reads Git objects, not a candidate's executable programs. Published views require independently trusted verification. Explicit preview is provisional and not a public edition. Source remains the authority; generated HTML, caches, indexes and site-origin configuration do not define an edition.

<a name="routes"></a>

| Representation | Meaning |
| --- | --- |
| editions/REV/read/index.html | Manuscript reader in a work site |
| editions/REV/read/supporting/SLUG.html | Supporting reader |
| read/source.gfm and read/supporting/SLUG.gfm | Exact source bytes for the respective document |
| read/cite/passage/ANCHOR.json | Manuscript passage citation |
| read/supporting/SLUG.cite/passage/ANCHOR.json | Supporting passage citation |
| source.bundle | Exact source Git bundle for the edition |

<a name="linking"></a>

Within an edition, document links resolve to the corresponding reader and stable passage anchors. A historical edition never redirects a relative document link to a newer edition. Source downloads and citations remain tied to the actual source path and revision.

<a name="records"></a>

The generator emits VIEW.json (guavajam.view.v1), NAV.json (guavajam.navigation.v1), document-navigation descriptors, and a site manifest (guavajam.site.v1) with derived catalog and edition views. These describe a generated representation; implementation-private caches and search transport can be rebuilt. A consumer that needs exact interchange should use the native producers and validators rather than infer schema from HTML.

<a name="owners"></a>

See [renderer](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/renderer.py), [citation routes](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/citation_routes.py), [navigation tests](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/some-implementations/a-guavajam-static-website-generator/tests/test_navigation.py), [render](reference-generator-render.md), [site](reference-generator-site.md), and [update](reference-generator-update.md).
