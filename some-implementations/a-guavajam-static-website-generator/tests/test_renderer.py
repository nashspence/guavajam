"""Exercise an independent Git repository, real Pandoc, and real OpenPGP signing."""
from __future__ import annotations
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from guavajam.media import decode, declarations, MediaError
from a_guavajam_static_website_generator.renderer import RenderError, render, revision

SRC = '''---
schema: guavajam.work.v1
title: Field Notes
author: Example Author
language: en
rights: all-rights-reserved
---

<a id="opening"></a>
## Opening

See [the recording](#demonstration), [the source](supporting/note.md#claim), and [the transcript](#demo-transcript).

<a id="demonstration"></a>
## Recording

```guavajam-media
{
  "id": "demonstration",
  "kind": "video",
  "title": "Field recording",
  "src": "https://media.example.org/sha256/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa.mp4",
  "poster": "https://media.example.org/sha256/bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb.webp",
  "captions": "https://media.example.org/sha256/cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc.vtt",
  "language": "en",
  "label": "English",
  "transcript": "#demo-transcript"
}
```

<a id="demo-transcript"></a>
## Transcript

The speaker says hello, and the background wind increases.
'''
SUPPORT = '---\ntitle: Supporting note\n---\n\n<a name="claim"></a>\n\nIndependent claim with a stable source anchor.\n'
ORIGIN = 'https://media.example.org'


def command(root, *args, env=None):
    p = subprocess.run(args, cwd=root, env=env, capture_output=True, text=True)
    if p.returncode: raise AssertionError(f'{args}: {p.stderr}')
    return p.stdout.strip()


class PortableViewTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name) / 'source'
        self.root.mkdir()
        command(self.root, 'git','init','-q','-b','main')
        command(self.root, 'git','config','user.name','Fixture')
        command(self.root, 'git','config','user.email','fixture@example.org')
        (self.root/'content').mkdir(exist_ok=True)
        (self.root/'content/asset-policy.json').write_text('{"origin": "'+ORIGIN+'"}\n')
        location = self.root/'content'
        (location/'supporting').mkdir(parents=True)
        (location/'manuscript.md').write_text(SRC)
        (location/'supporting/note.md').write_text(SUPPORT)
        command(self.root, 'git','add','-A')
        command(self.root, 'git','commit','-qm','Draft')
        self.rev = command(self.root, 'git','rev-parse','HEAD')
        self.output = Path(self.temporary.name) / 'view'

    def test_pinned_git_revision_renders_portably_with_no_runtime_scripts(self):
        self.assertEqual(2,render(self.root,self.rev,self.output,preview=True))
        text = (self.output/'index.html').read_text()
        self.assertIn('Unsigned proposed edition, not issued.',text)
        self.assertNotIn('UNSIGNED PREVIEW',text)
        self.assertIn('<dt>Git commit</dt><dd>'+self.rev,text)
        self.assertEqual(1,text.count('id="opening"'))
        self.assertIn('href="supporting/note.html#claim"',text)
        self.assertIn('<video controls playsinline',text)
        self.assertIn('<track kind="captions"',text)
        self.assertIn('Content-Security-Policy',text)
        self.assertIn('media-src https://media.example.org',text)
        self.assertNotIn('<script',text)
        self.assertIn('id="claim"',(self.output/'supporting/note.html').read_text())
        view=json.loads((self.output/'VIEW.json').read_text())
        self.assertEqual(self.rev,view['canonical']['revision'])
        self.assertEqual('content/manuscript.md',view['canonical']['manuscript'])
        self.assertTrue(view['preview'])
        with self.assertRaisesRegex(RenderError,'new or empty'):
            render(self.root,self.rev,self.output,preview=True)

    def test_managed_media_and_plain_asset_links_use_file_icons_not_external_icons(self):
        source = SRC + '\n[Image file](' + ORIGIN + '/sha256/' + 'b'*64 + '.webp) and ' \
            '[Outside file](https://elsewhere.example/downloads/report.pdf).\n'
        (self.root/'content/manuscript.md').write_text(source)
        command(self.root,'git','add','-A')
        command(self.root,'git','commit','-qm','Asset link boundary')
        rev = command(self.root,'git','rev-parse','HEAD')
        # A mutable checkout policy must not determine an older edition's cues.
        (self.root/'content/asset-policy.json').write_text('{"origin":"https://different.example"}')
        render(self.root,rev,self.output,preview=True)
        html = (self.output/'index.html').read_text()
        for href, name, mime, download in [
            (ORIGIN + '/sha256/' + 'a'*64 + '.mp4', 'file-video', 'video/mp4', True),
            (ORIGIN + '/sha256/' + 'b'*64 + '.webp', 'file-image', 'image/webp', False),
            ('https://elsewhere.example/downloads/report.pdf', 'external-link', '', False),
        ]:
            match = re.search(r'<a href="' + re.escape(href) + r'"([^>]*)>(.*?)</a>', html, re.S)
            self.assertIsNotNone(match, href)
            attrs, control = match.groups()
            self.assertEqual(download, bool(re.search(r'\sdownload(?:[=\s]|$)', attrs)))
            self.assertEqual(1, control.count('<svg'))
            self.assertIn('guavajam-icon-' + name, control)
            if mime:
                self.assertIn('type="' + mime + '"', attrs)

    def test_adjacent_transcript_retains_heading_and_citation_controls(self):
        from a_guavajam_static_website_generator.citation_pages import add_passage_links
        from a_guavajam_static_website_generator.citation_routes import citation_href
        source = SRC + '\n<a id="transcript-detail"></a>\n### Detail\n\nMore transcript prose.\n\n<a id="next-section"></a>\n## Next section\n\nOrdinary manuscript prose.\n'
        (self.root/'content/manuscript.md').write_text(source)
        command(self.root,'git','add','-A')
        command(self.root,'git','commit','-qm','Transcript boundaries')
        rev = command(self.root,'git','rev-parse','HEAD')
        render(self.root,rev,self.output,preview=True)
        html = (self.output/'index.html').read_text()
        self.assertIn('class="guavajam-media-unit guavajam-media-unit-video" role="group" aria-label="Field recording"',html)
        section = re.search(r'<section class="guavajam-transcript" aria-labelledby="demo-transcript">(.*?)</section>',html,re.S)[1]
        self.assertIn('<h2 id="demo-transcript">',section)
        self.assertNotIn('guavajam-permalink',section.split('</h2>',1)[0])
        self.assertIn('<h3 id="transcript-detail">',section)
        self.assertIn('More transcript prose.',section)
        self.assertNotIn('next-section',section)
        self.assertEqual(1,html.count('id="demo-transcript"'))
        anchors = [{'anchor': anchor, 'position': position} for position, anchor in enumerate(
            ('opening','demonstration','demo-transcript','transcript-detail','next-section'))]
        cited = add_passage_links(html,'index.html','content/manuscript.md',anchors,0)
        for anchor in ('demonstration','demo-transcript'):
            heading = re.search(r'<h2 id="' + anchor + r'">(.*?)</h2>',cited,re.S)[1]
            self.assertNotIn('guavajam-permalink',heading)
            self.assertNotIn('guavajam-passage-cite',heading)
            self.assertEqual(1,cited.count('id="' + anchor + '"'))
        self.assertIn('guavajam-permalink',re.search(r'<h3 id="transcript-detail">(.*?)</h3>',cited,re.S)[1])
        self.assertIn('guavajam-passage-cite',re.search(r'<h3 id="transcript-detail">(.*?)</h3>',cited,re.S)[1])
        row = re.search(r'<ul class="guavajam-media-linkline"[^>]*>(.*?)</ul>',cited,re.S)[1]
        self.assertEqual(['Cite video','Cite transcript','Video permalink','Transcript permalink',
                          'Download video (video/mp4)'],re.findall(r'<a [^>]*aria-label="([^"]+)"',row))
        self.assertEqual([citation_href('content/manuscript.md',1,'demonstration'),
                          citation_href('content/manuscript.md',2,'demo-transcript'),
                          '#demonstration','#demo-transcript',
                          ORIGIN+'/sha256/'+'a'*64+'.mp4'],re.findall(r'<a [^>]*href="([^"]+)"',row))
        self.assertEqual(2,row.count('guavajam-icon-quote'))
        self.assertEqual(2,row.count('guavajam-icon-hash'))
        self.assertEqual(1,row.count('guavajam-icon-file-video'))
        self.assertIn('download type="video/mp4"',row)
        draft_row = re.search(r'<ul class="guavajam-media-linkline"[^>]*>(.*?)</ul>',html,re.S)[1]
        self.assertNotIn('guavajam-passage-cite',draft_row)
        self.assertEqual(3,draft_row.count('<li>'))

    def test_dedicated_code_uses_source_identity_and_exact_committed_payload(self):
        from a_guavajam_static_website_generator.citation_pages import add_passage_links
        from a_guavajam_static_website_generator.citation_routes import citation_href
        import hashlib
        payload=b'def identity(value):\r\n    return value  \r\n'
        source=SRC.encode()+b'\r\n<a id="listing"></a>\r\n## Listing\r\n\r\n~~~python\r\n'+payload+b'~~~\r\n'
        (self.root/'content/manuscript.md').write_bytes(source)
        command(self.root,'git','add','-A');command(self.root,'git','commit','-qm','Dedicated code listing')
        rev=command(self.root,'git','rev-parse','HEAD')
        render(self.root,rev,self.output,preview=True)
        html=(self.output/'index.html').read_text()
        digest=hashlib.sha256(payload).hexdigest()
        self.assertEqual(payload,(self.output/'downloads'/(digest+'.bin')).read_bytes())
        self.assertEqual(source,(self.output/'source.gfm').read_bytes())
        self.assertIn('download="'+digest+'.txt" type="text/plain"',html)
        self.assertIn('class="sourceCode python"',html)
        self.assertNotIn('Cite code',html)
        anchors=[{'anchor':a,'position':i} for i,a in enumerate(('opening','demonstration','demo-transcript','listing'))]
        cited=add_passage_links(html,'index.html','content/manuscript.md',anchors,0)
        row=re.search(r'<ul class="guavajam-media-linkline"[^>]*data-guavajam-media-scope="code-only">(.*?)</ul>',cited,re.S)[1]
        self.assertEqual(['Cite code','Code permalink','Download code (text/plain)'],re.findall(r'<a [^>]*aria-label="([^"\n]+)"',row))
        self.assertEqual([citation_href('content/manuscript.md',3,'listing'),'#listing','downloads/'+digest+'.bin'],re.findall(r'<a [^>]*href="([^"\n]+)"',row))
        self.assertNotIn('guavajam-permalink',re.search(r'<h2 id="listing">(.*?)</h2>',cited,re.S)[1])
        self.assertEqual(1,cited.count('id="listing"'))

    def test_standalone_images_keep_native_gfm_and_verified_section_identities(self):
        from a_guavajam_static_website_generator.citation_pages import add_passage_links
        from a_guavajam_static_website_generator.citation_routes import citation_href
        import hashlib
        remote = ORIGIN + '/sha256/' + 'd'*64 + '.svg'
        local = b'<svg xmlns="http://www.w3.org/2000/svg" width="100" height="50"><rect width="100" height="50" fill="navy"/></svg>\n'
        assets = self.root/'content/assets'
        assets.mkdir()
        (assets/'diagram.svg').write_bytes(local)
        source = SRC + f'''
<a id="diagram"></a>
## Diagram

![A blue radius]({remote} "Radius and velocity")

[Visual description](#diagram-words)

<a id="diagram-words"></a>
### Explanation

The radius is perpendicular to the velocity.

<a id="small"></a>
## Small image

![A small rectangle](assets/diagram.svg)

<a id="mixed"></a>
## Surrounding prose

An inline ![inline marker]({remote}) within a sentence.

> ![quoted image]({remote})

![A contextual image]({remote})

Ordinary manuscript prose.
'''
        (self.root/'content/manuscript.md').write_text(source)
        command(self.root,'git','add','-A')
        command(self.root,'git','commit','-qm','Native image figures')
        rev = command(self.root,'git','rev-parse','HEAD')
        render(self.root,rev,self.output,preview=True)
        html = (self.output/'index.html').read_text()
        self.assertEqual(3,html.count('class="guavajam-media-unit guavajam-media-unit-image"'))
        self.assertIn('alt="A blue radius"',html)
        self.assertIn('alt="inline marker"',html)
        self.assertIn('alt="quoted image"',html)
        self.assertIn('<span class="guavajam-media-title">Radius and velocity</span>',html)
        self.assertNotIn('<span class="guavajam-media-title">A small rectangle</span>',html)
        self.assertIn('<section class="guavajam-media-description" aria-labelledby="diagram-words">',html)
        self.assertEqual(local,(self.output/'downloads'/(hashlib.sha256(local).hexdigest()+'.bin')).read_bytes())
        self.assertEqual(source.encode(),(self.output/'source.gfm').read_bytes())
        anchors = [{'anchor': anchor, 'position': i} for i, anchor in enumerate(
            ('opening','demonstration','demo-transcript','diagram','diagram-words','small','mixed'))]
        cited = add_passage_links(html,'index.html','content/manuscript.md',anchors,0)
        def row(scope):
            return re.search(r'<ul class="guavajam-media-linkline"[^>]*data-guavajam-media-scope="' + scope + r'">(.*?)</ul>',cited,re.S)[1]
        described = row('image-described')
        self.assertEqual(['Cite image','Cite description','Image permalink','Description permalink',
                          'Download image (image/svg+xml)'],re.findall(r'<a [^>]*aria-label="([^"]+)"',described))
        self.assertEqual([citation_href('content/manuscript.md',3,'diagram'),
                          citation_href('content/manuscript.md',4,'diagram-words'),
                          '#diagram','#diagram-words',remote],re.findall(r'<a [^>]*href="([^"]+)"',described))
        self.assertEqual(['Cite image','Image permalink','Download image (image/svg+xml)'],
                         re.findall(r'<a [^>]*aria-label="([^"]+)"',row('image-only')))
        self.assertIn('download="' + hashlib.sha256(local).hexdigest() + '.svg"',row('image-only'))
        self.assertEqual(['Download image (image/svg+xml)'],
                         re.findall(r'<a [^>]*aria-label="([^"]+)"',row('image-unanchored')))
        for anchor in ('diagram','diagram-words','small'):
            self.assertEqual(1,cited.count('id="' + anchor + '"'))
            self.assertNotIn('guavajam-permalink',re.search(r'<h[23] id="' + anchor + r'">(.*?)</h[23]>',cited,re.S)[1])
        self.assertIn('guavajam-permalink',re.search(r'<h2 id="mixed">(.*?)</h2>',cited,re.S)[1])

    def test_unlinked_adjacent_description_and_shared_description_stay_separate(self):
        remote = ORIGIN + '/sha256/' + 'd'*64 + '.png'
        source = SRC + f'''
<a id="first-image"></a>
## First image

![First]({remote})

<a id="unlinked"></a>
## Visual description

Not an explicitly linked description.

<a id="second-image"></a>
## Second image

![Second]({remote})

[Visual description](#shared)

<a id="shared"></a>
## Shared description

Text about multiple images.

<a id="third-image"></a>
## Third image

![Third]({remote})

[Visual description](#shared)
'''
        (self.root/'content/manuscript.md').write_text(source)
        command(self.root,'git','add','-A')
        command(self.root,'git','commit','-qm','Ambiguous image descriptions')
        rev = command(self.root,'git','rev-parse','HEAD')
        render(self.root,rev,self.output,preview=True)
        html = (self.output/'index.html').read_text()
        self.assertNotIn('data-guavajam-media-scope="image-described"',html)
        self.assertEqual(1,html.count('data-guavajam-media-scope="image-only"'))
        self.assertEqual(2,html.count('data-guavajam-media-scope="image-unanchored"'))
        for anchor in ('unlinked','second-image','shared','third-image'):
            heading = re.search(r'<h2 id="' + anchor + r'">(.*?)</h2>',html,re.S)[1]
            self.assertIn('guavajam-permalink',heading)
        self.assertGreaterEqual(html.count('href="#shared"'),3)

    def test_image_downloads_share_the_bounded_deduplicated_registry_atomically(self):
        assets=self.root/'content/assets';assets.mkdir()
        paragraphs=[]
        for number in range(257):
            (assets/f'tile-{number}.svg').write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1">'
                f'<rect width="1" height="1" fill="#{number:06x}"/></svg>')
            paragraphs.append(f'![Tile {number}](assets/tile-{number}.svg)')
        prefix=SRC+'\n<a id="tiles"></a>\n## Tiles\n\n'
        (self.root/'content/manuscript.md').write_text(prefix+'\n\n'.join(paragraphs)+'\n')
        command(self.root,'git','add','-A');command(self.root,'git','commit','-qm','Image output budget')
        revision=command(self.root,'git','rev-parse','HEAD')
        with self.assertRaisesRegex(RenderError,'256-file/256-MiB'):
            render(self.root,revision,self.output,preview=True)
        self.assertFalse(self.output.exists(),'a refused image export never publishes partial readers')
        # Repeated uses add no duplicate downloads, even at the exact boundary.
        source=prefix+'\n\n'.join(paragraphs[:256]+[paragraphs[0]])+'\n'
        (self.root/'content/manuscript.md').write_text(source)
        command(self.root,'git','add','-A');command(self.root,'git','commit','-qm','Deduplicated image output')
        revision=command(self.root,'git','rev-parse','HEAD')
        render(self.root,revision,self.output,preview=True)
        self.assertEqual(256,len(list((self.output/'downloads').iterdir())))
        self.assertEqual(source.encode(),(self.output/'source.gfm').read_bytes())

    def test_draft_identity_is_rendered_once_in_the_metadata_introduction(self):
        render(self.root, self.rev, self.output, preview=True)
        html=(self.output/'index.html').read_text()
        body=html.split('<body>',1)[1]
        header=re.search(r'<header class="guavajam-reader-metadata">(.*?)</header>',body,re.S)[1]
        self.assertIn('<dt>Title</dt><dd><h1>Field Notes</h1></dd>',header)
        self.assertIn('<dt>Author</dt><dd>Example Author</dd>',header)
        self.assertNotIn('Field Notes',body.replace(header,''))
        self.assertNotIn('Example Author',body.replace(header,''))
        self.assertEqual(1,body.count('<h1'))
        self.assertLess(body.index(header),body.index('<hr class="guavajam-document-divider">'))
        self.assertIn('Unsigned proposed edition, not issued.',body)
        citation=json.loads((self.output/'source.citation.json').read_text())
        self.assertEqual(self.rev,citation['revision'])
        self.assertEqual('guavajam.source-citation.v1',citation['schema'])

    def test_revision_is_never_a_branch_or_floating_tag(self):
        for wrong in ('HEAD','main','v1','A'*40,'a'*39,'a'*41):
            with self.subTest(wrong=wrong),self.assertRaises(RenderError):
                revision(self.root,wrong)
        # A newer commit must not change an earlier view's citation or content.
        (self.root/'content/manuscript.md').write_text(SRC.replace('Field Notes','Changed Notes'))
        command(self.root,'git','add','-A');command(self.root,'git','commit','-qm','Change after publication')
        render(self.root,self.rev,self.output,preview=True)
        self.assertIn('<title>Field Notes', (self.output/'index.html').read_text())
        self.assertNotIn('Changed Notes', (self.output/'index.html').read_text())

    def test_all_unreviewed_html_and_external_media_are_rejected(self):
        for change in ('<script>alert(1)</script>',
                       '<img src="https://evil.example/spy">',
                       '[bad](javascript:alert(1))',
                       '![bad](https://evil.example/x.png)'):
            with self.subTest(change=change):
                manuscript=self.root/'content/manuscript.md'
                manuscript.write_text(SRC+'\n'+change+'\n')
                command(self.root,'git','add','-A');command(self.root,'git','commit','-qm','Unsafe example')
                newsha=command(self.root,'git','rev-parse','HEAD')
                with self.assertRaises((RenderError,MediaError)):
                    render(self.root,newsha,self.output,preview=True)
        self.assertFalse(self.output.exists())

    def test_valid_signature_is_required_without_explicit_preview(self):
        with self.assertRaisesRegex(RenderError,'external GPG fingerprint or SSH'):
            render(self.root,self.rev,self.output)

    def test_ssh_trust_file_must_be_external_and_cannot_be_a_preview_fallback(self):
        key=Path(self.temporary.name)/'inside-policy-key'
        command(self.root,'ssh-keygen','-q','-t','ed25519','-N','','-f',str(key))
        command(self.root,'git','config','gpg.format','ssh')
        command(self.root,'git','config','user.signingkey',str(key))
        command(self.root,'git','commit','--amend','-S','-m','Publish Field Notes')
        candidate=command(self.root,'git','rev-parse','HEAD')
        signers=self.root/'allowed-signers'
        signers.write_text('fixture namespaces="git" '+key.with_suffix('.pub').read_text())
        with self.assertRaisesRegex(RenderError,'external bounded authority'):
            render(self.root,candidate,self.output,allowed_signers=signers)
        with self.assertRaisesRegex(RenderError,'preview cannot be combined'):
            render(self.root,candidate,self.output,allowed_signers=signers,preview=True)
        signers.unlink()

    def test_signed_revision_with_external_trust_is_rendered(self):
        if not shutil.which('gpg') or not shutil.which('gpgconf'):
            self.skipTest('OpenPGP agent unavailable; SSH signatures exercised separately')
        home=Path(self.temporary.name)/'gpg';home.mkdir(mode=0o700)
        env={**os.environ,'GNUPGHOME':str(home)}
        agent=subprocess.run(['gpgconf','--launch','gpg-agent'],env=env,capture_output=True,timeout=30,check=False)
        if agent.returncode:
            self.skipTest('OpenPGP agent unavailable; SSH signatures exercised separately')
        command(self.root,'gpg','--batch','--pinentry-mode','loopback','--passphrase','',
                '--quick-generate-key','Viewer Fixture <fixture@example.org>','ed25519','sign','0',env=env)
        listing=command(self.root,'gpg','--batch','--with-colons','--list-secret-keys',env=env)
        fingerprint=next(x.split(':')[9] for x in listing.splitlines() if x.startswith('fpr:'))
        command(self.root,'git','config','user.signingkey',fingerprint)
        command(self.root,'git','config','gpg.format','openpgp')
        command(self.root,'git','-c','commit.gpgSign=true','commit','--amend','-S',
                '-m','Publish Field Notes',env=env)
        signed=command(self.root,'git','rev-parse','HEAD')
        with patch.dict(os.environ,{'GNUPGHOME':str(home)}):
            self.assertEqual(2,render(self.root,signed,self.output,fingerprints=[fingerprint]))
            self.assertIn('Verified signed source',(self.output/'index.html').read_text())
            with self.assertRaisesRegex(RenderError,'untrusted'):
                render(self.root,signed,Path(self.temporary.name)/'bad', fingerprints=['0'*40])

    def test_real_ssh_publication_uses_only_external_signer_authority(self):
        key=Path(self.temporary.name)/'fixture-key'
        command(self.root,'ssh-keygen','-q','-t','ed25519','-N','','-f',str(key))
        command(self.root,'git','config','gpg.format','ssh');command(self.root,'git','config','user.signingkey',str(key))
        command(self.root,'git','commit','--amend','-S','-m','Publish fixture')
        revision=command(self.root,'git','rev-parse','HEAD')
        signers=Path(self.temporary.name)/'allowed-signers';signers.write_text('fixture namespaces="git" '+key.with_suffix('.pub').read_text())
        self.assertEqual(2,render(self.root,revision,self.output,allowed_signers=signers))
        self.assertIn('Verified signed source',(self.output/'index.html').read_text())


class ContractTests(unittest.TestCase):
    def test_media_grouping_preserves_nonadjacent_shared_and_overlapping_sections(self):
        from a_guavajam_static_website_generator.presentation import group_media_transcripts

        def media():
            return {'t': 'RawBlock', 'c': ['html', '<figure class="guavajam-media"></figure>']}

        def heading(anchor, level=2):
            return {'t': 'Header', 'c': [level, [anchor, [], []], [{'t': 'Str', 'c': anchor}]]}

        def para():
            return {'t': 'Para', 'c': [{'t': 'Str', 'c': 'Text'}]}

        def item(anchor, ident='recording'):
            return {'id': ident, 'kind': 'audio', 'title': 'Recording', 'transcript': '#' + anchor}

        first, second = media(), media()
        cases = [
            ([first, para(), heading('transcript'), para()], {id(first): item('transcript')}),
            ([first, heading('transcript'), para(), second], {id(first): item('transcript'), id(second): item('transcript', 'second')}),
            ([first, heading('transcript'), para(), heading('inner', 3), second, para(),
              heading('other', 3), para()], {id(first): item('transcript'), id(second): item('other', 'second')}),
        ]
        for blocks, specs in cases:
            with self.subTest(blocks=blocks):
                result = group_media_transcripts({'blocks': blocks}, specs)
                self.assertEqual(blocks, result['blocks'])

    def test_adjacent_but_differently_owned_media_preserves_heading_controls(self):
        from a_guavajam_static_website_generator.presentation import group_media_transcripts
        owner = {'t': 'Header', 'c': [2, ['actual-owner', [], []], [{'t': 'Str', 'c': 'Owner'}]]}
        media = {'t': 'RawBlock', 'c': ['html', '<figure class="guavajam-media"></figure>']}
        transcript = {'t': 'Header', 'c': [2, ['transcript', [], []], [{'t': 'Str', 'c': 'Transcript'}]]}
        item = {'id': 'declared-elsewhere', 'kind': 'audio', 'title': 'Recording', 'transcript': '#transcript'}
        result = group_media_transcripts({'blocks': [owner, media, transcript]}, {id(media): item})
        self.assertIn(owner,result['blocks'])
        self.assertIn(transcript,result['blocks'])
        self.assertEqual('<figure class="guavajam-media"></figure>',media['c'][1])
        self.assertTrue(any('guavajam-media-unit' in block['c'][1]
                            for block in result['blocks'] if block['t'] == 'RawBlock'))

    def test_duplicate_unknown_and_untrusted_media_fields_fail(self):
        valid=json.loads(SRC.split('```guavajam-media\n',1)[1].split('\n```',1)[0])
        self.assertEqual('video',decode(json.dumps(valid),ORIGIN)['kind'])
        variants=[{**valid,'src':'https://evil.example/sha256/'+'a'*64+'.mp4'},
                  {**valid,'src':'http://media.example.org/sha256/'+'a'*64+'.mp4'},
                  {**valid,'src':valid['src']+'?versionId=x'},
                  {**valid,'autoplay':'true'},
                  {**valid,'captions':None},
                  {**valid,'sound':'none'},
                  {k:v for k,v in valid.items() if k!='poster'}]
        for item in variants:
            with self.subTest(item=str(item)[:150]),self.assertRaises(MediaError):
                decode(json.dumps(item),ORIGIN)
        with self.assertRaises(MediaError):
            decode('{"kind":"audio","kind":"video"}', ORIGIN)
