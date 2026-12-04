"""A document's own tools and exact, recoverable edition source downloads."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import tempfile
import unittest

from guavajam_test_support.discovery_fixture import Publisher
from guavajam.publication_commit import verify
from a_guavajam_static_website_generator.icons import finish_html
from a_guavajam_static_website_generator.site import build_site
from test_icons import Tags


class DocumentToolsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.publisher = Publisher(self.root / 'publisher')
        supporting = self.publisher.repo / 'content/supporting'; supporting.mkdir()
        (supporting / 'note.md').write_text("""---
title: Evidence note
abstract: Independent observations supporting the manuscript.
metadata:
  type: spec
  basis: authored
  Type: Observation
  Scope: '<script>literal evidence</script>'
  Stations:
    - North & South
    - Estuary
---

<a id="metadata"></a>

<a id="section-overview"></a>

## Overview

<a id="overview-text"></a>

Independent observations.

<a id="section-detail"></a>

### Detailed observations

<a id="detail-text"></a>

The source evidence.

<a id="section-method"></a>

## Method

<a id="method-text"></a>

A repeatable procedure.

<a id="section-closing"></a>

## Closing

<a id="closing-text"></a>

A bounded conclusion.

<a id="fields-reference"></a>

See [the declared fields](#metadata).
""")
        (supporting / 'plain.md').write_text('---\ntitle: Plain note\n---\n\n<a id="observation"></a>\n\nAn unsectioned observation.\n')
        with (supporting / 'plain.md').open('a') as stream:
            for number in (1, 2, 3):
                stream.write(f'\n<a name="step-{number}"></a>\n\n{number}. Separately citable evidence {number}.\n')
        with (supporting / 'plain.md').open('a') as stream:
            stream.write("""
<a name="separate-nine"></a>

9. A final one-digit item.

<a name="interruption"></a>

This paragraph interrupts the numbered run.

<a name="separate-ten"></a>

10. An independently numbered item after the interruption.

<a name="dot-nine"></a>

9. An item with a period delimiter.

<a name="paren-ten"></a>

10) An item with a different delimiter.

<a name="multiple-items"></a>

97. An ordinary list's first item.
98. Its second item remains in the same list.

<a name="quoted-number"></a>

> 97. A quoted ordinary list.
""")
        manuscript = self.publisher.repo / 'content/manuscript.md'
        with manuscript.open('a') as stream:
            stream.write('\n<a id="fields-reference"></a>\n## Evidence fields\n\nSee [the supporting metadata](supporting/note.md#metadata).\n')
        self.revision = self.publisher.publish('Add reviewed supporting evidence')
        self.publisher.git('switch', '-c', 'private-draft')
        (self.publisher.repo / 'draft.txt').write_text('A draft outside the selected edition.')
        self.publisher.git('add', 'draft.txt'); self.publisher.git('commit', '-qm', 'Private draft')
        self.private = self.publisher.git('rev-parse', 'HEAD')
        self.publisher.git('switch', 'guavajam')
        self.before = self.publisher.git('show-ref')
        self.output = self.root / 'site'
        build_site(self.publisher.repo, self.output, **self.publisher.trust,
                   repository='https://publication.example/work.git')
        self.edition = self.output / 'editions' / self.revision
        self.read = self.edition / 'read'

    def test_supporting_menu_uses_the_documents_own_contents_metadata_and_source(self):
        html = (self.read / 'supporting/note.html').read_text()
        menu = re.search(r'<nav class="guavajam-actions guavajam-version-menu" aria-label="Document links"[^>]*>(.*?)</nav>', html, re.S)
        self.assertIsNotNone(menu)
        links = [attrs for tag, attrs in Tags(menu[1]).tags if tag == 'a']
        self.assertEqual(['note.contents.html'], [link['href'] for link in links])
        self.assertEqual(['Contents'], [link['aria-label'] for link in links])
        self.assertFalse(any('download' in link for link in links))
        self.assertLess(menu.start(), html.index('<header class="guavajam-reader-metadata"'))
        self.assertNotIn('class="guavajam-contents"', html)
        for link in links:
            self.assertTrue((self.read / 'supporting' / link['href']).is_file())
        self.assertEqual(self.publisher.git('show', self.revision + ':content/supporting/note.md') + '\n',
                         (self.read / 'supporting/note.gfm').read_text())

    def test_simple_numbered_passages_keep_independent_inline_citations(self):
        from a_guavajam_static_website_generator.citation_routes import passage_json
        html = (self.read / 'supporting/plain.html').read_text()
        for number in (1, 2, 3):
            anchor = f'step-{number}'
            match = re.search(r'<div\b(?=[^>]*\bid="' + anchor + r'")[^>]*>.*?</div>', html, re.S)
            self.assertIsNotNone(match)
            tags = Tags(match[0]).tags
            self.assertEqual('1', tags[0][1]['data-guavajam-number-width'])
            lists = [attrs for tag, attrs in tags if tag == 'ol']
            self.assertEqual([number], [int(attrs.get('start', '1')) for attrs in lists])
            self.assertEqual(1, sum(tag == 'li' for tag, _ in tags))
            self.assertEqual(1, sum(tag == 'p' for tag, _ in tags))
            paragraph = re.search(r'<li>\s*<p>(.*?)</p>\s*</li>', match[0], re.S)
            self.assertIsNotNone(paragraph)
            links = [attrs for tag, attrs in Tags(paragraph[1]).tags if tag == 'a']
            self.assertEqual(['#' + anchor, f'plain.cite/passage/{anchor}.json'],
                             [link['href'] for link in links])
            self.assertIn('guavajam-permalink', links[0]['class'].split())
            self.assertIn('guavajam-passage-cite', links[1]['class'].split())
            self.assertIn('download', links[1])
            citation = json.loads((self.read / passage_json('supporting/plain.html', anchor)).read_text())
            self.assertEqual(anchor, citation['anchor'])
            self.assertEqual('content/supporting/plain.md', citation['document'])
        self.assertEqual(self.publisher.git('show', self.revision + ':content/supporting/plain.md') + '\n',
                         (self.read / 'supporting/plain.gfm').read_text())

    def test_numbered_runs_respect_source_boundaries_and_ordinary_lists(self):
        html = (self.read / 'supporting/plain.html').read_text()
        for anchor, width, start, items in (
                ('separate-nine', '1', 9, 1), ('separate-ten', '2', 10, 1),
                ('dot-nine', '1', 9, 1), ('paren-ten', '2', 10, 1),
                ('multiple-items', None, 97, 2), ('quoted-number', None, 97, 1)):
            with self.subTest(anchor=anchor):
                match = re.search(r'<div\b(?=[^>]*\bid="' + anchor + r'")[^>]*>.*?</div>', html, re.S)
                self.assertIsNotNone(match)
                tags = Tags(match[0]).tags
                self.assertEqual(width, tags[0][1].get('data-guavajam-number-width'))
                lists = [attrs for tag, attrs in tags if tag == 'ol']
                self.assertEqual([start], [int(attrs.get('start', '1')) for attrs in lists])
                self.assertEqual(items, sum(tag == 'li' for tag, _ in tags))

    def test_supporting_contents_uses_local_anchors_and_nested_outline_rows(self):
        html = (self.read / 'supporting/note.contents.html').read_text()
        hrefs = [attrs.get('href') for tag, attrs in Tags(html).tags if tag == 'a']
        for anchor in ('section-overview', 'section-detail', 'section-method', 'section-closing'):
            self.assertIn('note.html#' + anchor, hrefs)
        self.assertNotIn('index.html#opening', hrefs)
        self.assertIn('<span class="guavajam-link-label">Overview</span></p><ol>', html)
        self.assertIn('<h2>Table of Contents</h2>', html)
        self.assertIn('guavajam-scrollline', html)
        self.assertIn('aria-label="Evidence note"', html)
        empty = (self.read / 'supporting/plain.contents.html').read_text()
        self.assertIn('No individually titled sections were declared in this document.', empty)
        self.assertNotIn('<script', html)

    def test_document_metadata_keeps_literal_fields_separate_from_edition_provenance(self):
        html = (self.read / 'supporting/note.html').read_text()
        for text in ('Evidence note', 'Independent observations supporting the manuscript.',
                     '&lt;script&gt;literal evidence&lt;/script&gt;', 'North &amp; South', 'Estuary',
                     self.revision, 'content/supporting/note.md'):
            self.assertIn(text, html)
        self.assertNotIn('<script>', html)
        self.assertIn('href="note.citation.json" download', html)
        self.assertIn('href="../../SOURCE.json" download', html)
        self.assertIn('href="../../source.bundle" download', html)
        plain = (self.read / 'supporting/plain.html').read_text()
        self.assertNotIn('No document metadata declared.', plain)
        self.assertNotIn('class="guavajam-declared-metadata"', plain)

    def test_declared_fields_stay_in_the_reader_introduction_and_source_links_resolve(self):
        note = (self.read / 'supporting/note.html').read_text()
        header, body = note.split('<hr class="guavajam-document-divider">', 1)
        self.assertIn('id="metadata"', header)
        self.assertNotIn('guavajam-document-metadata', body)
        for value in ('literal evidence', 'North &amp; South', 'Estuary'):
            self.assertIn(value, header)
            self.assertNotIn(value, body)
        self.assertLess(header.index('>Rights</h2>'), header.index('>Locators</h2>'))
        self.assertLess(header.index('class="guavajam-declared-metadata"'), header.index('<details class="guavajam-metadata-disclosure">'))
        self.assertNotIn('>Declared metadata', header)
        self.assertRegex(header, r'<div class="guavajam-metadata-passage-controls"><a[^>]*href="#metadata"[^>]*>.*?</a><a class="guavajam-passage-cite"[^>]*href="note.cite/passage/metadata.json"[^>]*download[^>]*>.*?</a></div>')
        self.assertIn('<ul class="guavajam-metadata-values" role="list"><li>North &amp; South</li><li>Estuary</li></ul>', header)
        self.assertLess(header.index('id="metadata"'), header.index('<details class="guavajam-metadata-disclosure">'))
        self.assertLess(header.index('<details class="guavajam-metadata-disclosure">'), header.index('>Provenance</h2>'))
        self.assertIn('Publication metadata</span></summary>', header)
        for name, target in [('index.html', 'supporting/note.html#metadata'),
                             ('supporting/note.html', '#metadata')]:
            html = (self.read / name).read_text()
            links = [attrs.get('href') for tag, attrs in Tags(html).tags if tag == 'a']
            self.assertIn(target, links)
        self.assertIn('id="section-overview"', body)
        self.assertIn('id="overview-text"', body)
        self.assertEqual([], list(self.output.rglob('*metadata.html')))
        source = self.publisher.git('show', self.revision + ':content/supporting/note.md')
        self.assertEqual(source, (self.read / 'supporting/note.gfm').read_text().rstrip())

    def test_metadata_passages_link_to_the_canonical_reader_and_download(self):
        import sqlite3
        from a_guavajam_static_website_generator.citation_routes import passage_json
        expected = 'editions/' + self.revision + '/read/supporting/note.html#metadata'
        for database in (self.output / 'history.sqlite', self.edition / 'search/passages.sqlite'):
            with sqlite3.connect(database) as connection:
                rows = connection.execute("SELECT p.url FROM passages p "
                    "JOIN documents d ON d.id=p.document_id JOIN editions e ON e.id=p.edition_id "
                    "WHERE e.revision=? AND d.path='content/supporting/note.md' AND p.anchor='metadata'",
                    (self.revision,)).fetchall()
                self.assertEqual([(expected,)], rows)
        raw = json.loads((self.read / passage_json('supporting/note.html', 'metadata')).read_text())
        self.assertEqual('metadata', raw['anchor'])
        self.assertEqual('content/supporting/note.md', raw['document'])
        self.assertIn('content/supporting/note.md · #metadata', raw['recommended_string'])
        search = (self.read / 'search.html').read_text()
        download = next(attrs for tag, attrs in Tags(search).tags if tag == 'a' and attrs.get('id') == 'guavajam-search-download')
        self.assertEqual('application/vnd.sqlite3', download['type'])
        self.assertIn('download', download)
        self.assertTrue(download['href'].endswith('/search/passages.sqlite'))

    def test_literal_document_types_survive_reader_search_and_facet_discovery(self):
        import sqlite3
        from a_guavajam_static_website_generator.facet_options import emit_options
        source = self.publisher.git('show', self.revision + ':content/supporting/note.md')
        self.assertEqual(source + '\n', (self.read / 'supporting/note.gfm').read_text())
        header = (self.read / 'supporting/note.html').read_text().split('<hr class="guavajam-document-divider">')[0]
        expected = {'type': 'spec', 'basis': 'authored', 'Type': 'Observation'}
        for key, value in expected.items():
            self.assertIn('<dt>' + key + '</dt><dd>' + value + '</dd>', header)
        for database in (self.output / 'history.sqlite', self.edition / 'search/documents.sqlite',
                         self.edition / 'search/passages.sqlite'):
            with sqlite3.connect(database) as connection:
                fields = dict(connection.execute(
                    'SELECT f.key,f.value FROM document_facets f JOIN documents d ON d.id=f.document_id '
                    'JOIN editions e ON e.id=d.edition_id WHERE e.revision=? AND d.path=?',
                    (self.revision, 'content/supporting/note.md')))
                self.assertEqual(expected, {key: fields[key] for key in expected})
                matches = connection.execute(
                    'SELECT d.path FROM documents d JOIN document_facets t ON t.document_id=d.id '
                    'JOIN document_facets b ON b.document_id=d.id '
                    'WHERE t.key=? AND t.value=? AND b.key=? AND b.value=?',
                    ('type', 'spec', 'basis', 'authored')).fetchall()
                self.assertEqual([('content/supporting/note.md',)], matches)
            def items(descriptor):
                node = json.loads((database.parent / descriptor['url']).read_bytes())
                if 'items' in node:
                    yield from node['items']
                else:
                    for child in node['children']:
                        yield from items(child)
            descriptor = emit_options(database)
            root = json.loads((database.parent / descriptor['url']).read_bytes())
            options = {item['key']: item for item in items(root['metadata'])}
            for key, value in expected.items():
                self.assertEqual(key, options[key]['name'])
                values = list(items(options[key]['values']))
                self.assertEqual([(value, value)], [(item['key'], item['name']) for item in values])

    def test_repository_download_restores_the_exact_edition_without_private_branches(self):
        for revision in self.publisher.revisions:
            edition = self.output / 'editions' / revision
            html = (edition / 'read/index.html').read_text()
            self.assertIn('href="../source.bundle" download', html)
            self.assertNotIn('href="https://publication.example/work.git"', html)
            self.assertIn('https://publication.example/work.git', html)
            restored = self.root / ('restored-' + revision)
            subprocess.run(['git', 'clone', '--bare', str(edition / 'source.bundle'), str(restored)],
                           check=True, capture_output=True)
            tip = subprocess.check_output(['git', '--git-dir', str(restored), 'rev-parse', 'HEAD'], text=True).strip()
            self.assertEqual(revision, tip)
            self.assertEqual(revision, verify(restored, revision, **self.publisher.trust, online_media=False)['revision'])
            self.assertNotEqual(0, subprocess.run(['git', '--git-dir', str(restored), 'cat-file', '-e', self.private], capture_output=True).returncode)
        self.assertEqual(self.before, self.publisher.git('show-ref'))
        self.assertEqual('', self.publisher.git('status', '--porcelain'))

    def test_generated_document_pages_are_in_the_hashed_view_inventory(self):
        view = json.loads((self.read / 'VIEW.json').read_text())
        for name in ('supporting/note.contents.html', 'supporting/note.html',
                     'supporting/plain.contents.html', 'supporting/plain.html'):
            self.assertEqual(hashlib.sha256((self.read / name).read_bytes()).hexdigest(), view['files'][name])



class MetadataLinkStyleTests(unittest.TestCase):
    def test_standalone_metadata_links_have_navigation_spacing_without_prose_underlines(self):
        html = finish_html('<div class="guavajam-metadata-field"><dt>Source</dt><dd>'
                           '<a href="source.bundle" download>Git bundle</a></dd></div>'
                           '<p>See <a href="note.html">the supporting evidence</a> for context.</p>')
        field, paragraph = html.split('<p>', 1)
        self.assertIn('class="guavajam-icon-label"', field)
        self.assertNotIn('guavajam-text-link', field)
        self.assertIn('class="guavajam-text-link"', paragraph)


if __name__ == '__main__':
    unittest.main()
