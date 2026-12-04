---
title: "Media and passive supplements"
abstract: "How a work declares managed images, downloadable files, audio, video and their accessible transcripts."
metadata:
  type: contract element
  component: "guavajam"
  basis: authored
---

<a name="metadata"></a>

<a name="purpose"></a>

A *supplement* is an extra file supplied with a work. A *transcript* gives the spoken or meaningful recorded content in readable text. These rules describe which files can accompany a manuscript and how audio and video connect to their text. Follow [Publishing with external files](guide-assets.md) to prepare the files.

<a name="supplements"></a>

## Passive inputs

<a name="supplement"></a>

A manuscript may link to tracked passive supplements under content. The optional renderer exports their exact bytes. Images under content/assets use the allowed passive local formats and bounded size; supporting images require the approved HTTPS origin. External HTTPS links are references, not assurances of byte preservation.

<a name="media"></a>

## Media declaration

<a name="media-fields"></a>

A top-level guavajam-media fence contains strict JSON of at most 8 KiB. Required single-line string fields are kind (audio or video), id, src, title and transcript. id and transcript identify distinct explicit manuscript anchors; the transcript points to ordinary visible prose. Audio src is an approved MP3 URL and forbids video-only fields. Video src is MP4, poster is a supported raster image, sound is present or none (default present). Video with sound requires captions (VTT), language and label; silent video forbids those three. Up to 32 declarations.

<a name="sample"></a>

```json
{"kind":"audio","id":"recording","src":"https://assets.example.org/sha256/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa.mp3","title":"Example recording","transcript":"#transcript"}
```

<a name="sample-note"></a>

The synthetic digest illustrates field shape only. Actual qualification requires matching media bytes, policy and source anchors. Do not add a schema field to the declaration itself.

<a name="owner"></a>

Native [media declarations](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/src/guavajam/media.py), [format validation](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/src/guavajam/media_formats.py), [source tests](https://github.com/nashspence/guavajam/blob/4538caddfe5fca7adec330db2d0b6140ed31e820/tests/guavajam/test_media_formats.py) and [asset identity](contract-asset-identity.md).
