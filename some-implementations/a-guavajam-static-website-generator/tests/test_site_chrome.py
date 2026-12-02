"""Generated chrome and signed readers keep one clear content hierarchy."""
from html.parser import HTMLParser
import hashlib
import json
import re
from pathlib import Path
from unittest.mock import patch
import tempfile
import unittest

from a_guavajam_static_website_generator.site import citation_control, committer_identity, page
from a_guavajam_static_website_generator.directory_pages import _history_row, search_listing_open
from a_guavajam_static_website_generator.work_search import publication_navigation
from a_guavajam_static_website_generator.navigation import reader_navigation
from navigation_fixture import write_navigation
from a_guavajam_static_website_generator.citation_routes import source_download


class Controls(HTMLParser):
    def __init__(self, html):
        self.nodes = []
        super().__init__()
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        self.nodes.append((tag, dict(attrs)))


class ChromeTests(unittest.TestCase):
    def setUp(self):
        self.citation = {'schema': 'guavajam.source-citation.v1', 'hash_algorithm': 'sha1',
                         'revision': 'c' * 40, 'manuscript': 'content/manuscript.md'}

    def test_breadcrumb_is_normal_sized_single_title_and_citation_is_first(self):
        html = page('Work — v2', '<p>Abstract first.</p>',
                    ancestors=(('../../index.html', 'GuavaJam'), ('../index.html', 'Work')),
                    breadcrumb_current='v2', citation_record=self.citation,
                    citation_href='CITATION.json', citation_title='Work',
                    citation_authors='Morgan Reed', citation_edition=2,
                    citation_published='2025-01-02')
        nodes = Controls(html).nodes
        mains = [attrs for tag, attrs in nodes if tag == 'main']
        self.assertEqual([{'id': 'main'}], mains)
        self.assertIn('href="#main">Skip to content</a>', html)
        self.assertEqual(1, [tag for tag, _ in nodes].count('h1'))
        self.assertIn('aria-current="page">v2</h1>', html)
        self.assertIn('aria-label="Breadcrumb" tabindex="0"', html)
        self.assertIn('.guavajam-navigation h1 { color: var(--guavajam-ink); font: inherit;', html)
        self.assertNotIn('clamp(1.5rem, 3.5vw, 2rem)', html)
        self.assertLess(html.index('<div class="guavajam-citation"'), html.index('Abstract first.'))
        self.assertIn('Morgan Reed. <cite>Work</cite>. v2, 2025-01-02.', html)
        self.assertIn('Git commit <code>' + 'c' * 40 + '</code>', html)
        self.assertTrue(any(tag == 'a' and attrs.get('aria-label') == 'Download official citation JSON'
                            and 'download' in attrs and attrs.get('type') == 'application/json'
                            for tag,attrs in nodes))
        self.assertFalse(any(tag == 'input' and attrs.get('id') == 'guavajam-citation-value'
                             for tag, attrs in nodes))
        self.assertNotIn('<script', html)

    def test_generated_pages_use_one_system_typography_stack(self):
        html = page('Typography', '<h2>Section</h2><p>Prose</p>')
        reading = (Path(__file__).resolve().parents[1] /
                   'src/a_guavajam_static_website_generator/styles/reading.css').read_text()
        catalog = (Path(__file__).resolve().parents[1] /
                   'src/a_guavajam_static_website_generator/styles/catalog.css').read_text()
        for css in (reading, catalog):
            self.assertNotRegex(css, r'\b(?:Georgia|Cambria|Times New Roman)\b')
        self.assertIn('font: 1.0625rem/1.6 system-ui, sans-serif;', html)
        self.assertRegex(reading, r'h1, h2, h3, h4, h5, h6 \{\s*font-family: inherit;'
                         r'\s*font-weight: 600;\s*line-height: 1\.25;'
                         r'\s*letter-spacing: -\.015em;')
        self.assertIn('font: .97rem/1.6 system-ui, sans-serif;', reading)
        self.assertIn('font: 600 1.16rem/1.45 system-ui, sans-serif;', reading)
        self.assertIn('font: .94rem/1.55 system-ui, sans-serif;', catalog)
        # The typography change must not substitute system fonts for code and math.
        self.assertIn("ui-monospace, 'SFMono-Regular', Menlo, Consolas, monospace", reading)
        self.assertIn('<h2>Section</h2><p>Prose</p>', html)

    def test_citation_includes_exact_supporting_document_and_escapes_titles(self):
        supporting = {**self.citation, 'document': 'content/supporting/note.md'}
        html = citation_control(supporting, 'note.citation.json', title='Work & Research',
                                document_title='Note <One>', authors='Mara & Lee', edition_number=7)
        self.assertIn('Mara &amp; Lee. <cite>Note &lt;One&gt;</cite>. In <cite>Work &amp; Research</cite>. v7.', html)
        self.assertIn('content/supporting/note.md</code>', html)
        self.assertIn('<div class="guavajam-citation"', html)
        self.assertIn('href="note.citation.json" download', html)
        self.assertIn('class="guavajam-icon-fallback">Download JSON</span>', html)

    def test_list_count_is_the_keyboard_scroll_target_with_or_without_search(self):
        for title, feed in [('Works', 'feed.atom'), ('Versions', 'feed.atom'),
                            ('Documents', None), ('Passages', None)]:
            for controls, database in [('', None), ('', 'index.sqlite'),
                                       ('<form></form>', 'index.sqlite')]:
                with self.subTest(title=title, controls=bool(controls), database=database):
                    html = search_listing_open(title, 1234567, controls=controls,
                                               feed_href=feed, database_href=database)
                    nodes = Controls(html).nodes
                    header = next(attrs for _, attrs in nodes
                                  if attrs.get('class') == 'guavajam-list-header guavajam-scrollline')
                    self.assertNotIn('tabindex', header)
                    lanes = [attrs for _, attrs in nodes
                             if attrs.get('class') == 'guavajam-list-count guavajam-scrollline']
                    self.assertEqual(lanes, [{'class': 'guavajam-list-count guavajam-scrollline',
                                              'tabindex': '0', 'role': 'group', 'aria-label': 'List count'}])
                    self.assertIn('id="guavajam-search-status" role="status" aria-live="polite">'
                                  '1234567 total</p></div>', html)
                    if feed:
                        self.assertIn('1234567 total</p></div><a class="guavajam-feed-link"', html)
                    else:
                        self.assertNotIn('class="guavajam-feed-link"', html)

    def test_shared_list_chrome_reflows_with_compact_touch_enhancement(self):
        styles = (Path(__file__).resolve().parents[1] / 'src/a_guavajam_static_website_generator/styles/catalog.css').read_text()
        for component in ('.guavajam-scrollline', '.guavajam-actions', '.guavajam-pagination',
                          '.guavajam-record-list h3'):
            self.assertIn(component, styles)
        self.assertIn('scrollbar-width: none', styles)
        self.assertIn('flex-wrap: nowrap', styles)
        self.assertIn('flex-wrap: wrap', styles)
        self.assertIn('(any-pointer: coarse) and (any-hover: none)', styles)
        self.assertIn('(not (any-pointer: fine)) and (width > 320px)', styles)
        self.assertIn('minmax(0, max-content) minmax(0, max-content)', styles)
        self.assertIn('text-overflow: ellipsis', styles)
        self.assertIn('.guavajam-search-spinner', styles)
        self.assertIn('prefers-reduced-motion: reduce', styles)
        self.assertIn('.guavajam-visually-hidden', styles)

    def test_collection_has_no_fabricated_commit_and_footer_is_generator_only(self):
        html = page('GuavaJam', '<p>Collection description.</p>')
        self.assertNotIn('class="guavajam-citation"', html)
        self.assertNotIn('class="guavajam-feed-link"', html)
        self.assertIn('href="https://github.com/nashspence/guavajam"', html)
        self.assertIn('aria-label="a-guavajam-static-website-generator"', html)
        self.assertRegex(html, r'<time datetime="[0-9TZ:\-]+">[0-9TZ:\-]+</time>')
        self.assertNotIn('Rights:', html)
        self.assertNotIn('The Git revision is', html)

    def test_generator_footer_uses_real_utc_time_and_reproducible_epoch_when_requested(self):
        from unittest.mock import patch
        import os
        with patch.dict(os.environ, {'SOURCE_DATE_EPOCH': '1735689600'}):
            html = page('Work', '<p>Content.</p>')
        self.assertIn('<time datetime="2025-01-01T00:00:00Z">2025-01-01T00:00:00Z</time>', html)
        self.assertEqual(1, html.count('<footer>'))
        self.assertNotIn('Rights:', html)
        self.assertNotIn('Git revision is', html)

    def test_committer_contact_comes_from_git_and_rejects_invalid_mailto(self):
        header = (b'tree ' + b'0' * 40 + b'\ncommitter Morgan Reed <morgan@example.org> '
                  b'1795000000 +0000\n')
        with patch('guavajam.publication_protocol.commit', return_value=(header, b'')):
            self.assertEqual({'name': 'Morgan Reed', 'email': 'morgan@example.org'},
                             committer_identity(Path('/unused'), 'c' * 40))
        bad = header.replace(b'morgan@example.org', b'morgan@example.org?subject=Hello')
        with patch('guavajam.publication_protocol.commit', return_value=(bad, b'')):
            self.assertEqual('', committer_identity(Path('/unused'), 'c' * 40)['email'])

    def test_real_reader_hierarchy_puts_tools_before_inline_metadata(self):
        from guavajam_test_support.discovery_fixture import Publisher
        from a_guavajam_static_website_generator.site import build_site
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);publisher=Publisher(root/'publisher')
            publisher.source('Work','Authored methods.')
            directory=publisher.repo/'content/supporting';directory.mkdir(exist_ok=True)
            source='---\ntitle: "Note <untrusted> & evidence"\nmetadata:\n  Evidence: Literal <value>\n---\n\n<a id="declared"></a>\n\n<a id="observation"></a>\n\nReviewed evidence.\n'
            (directory/'note.md').write_text(source)
            revision=publisher.publish('Review supporting evidence')
            output=root/'site'
            build_site(publisher.repo,output,**publisher.trust,
                       repository='https://publication.example/work.git',search_assets='../../')
            read=output/'editions'/revision/'read'
            for name,title,tools in [('index.html','Work',['contents.html','documents.html','search.html']),
                                     ('supporting/note.html','Note &lt;untrusted&gt; &amp; evidence',['note.contents.html'])]:
                html=(read/name).read_text()
                menu=re.search(r'<nav class="guavajam-actions guavajam-version-menu"[^>]*>(.*?)</nav>',html,re.S)
                self.assertIsNotNone(menu)
                self.assertEqual(tools,[dict(attrs)['href'] for tag,attrs in __import__('test_icons').Tags(menu[1]).tags if tag=='a'])
                self.assertNotIn(' download',menu[1])
                self.assertLess(menu.start(),html.index('<header class="guavajam-reader-metadata">'))
                self.assertIn('<dt>Title</dt><dd><h1>'+title+'</h1></dd>',html)
                self.assertEqual(1,[tag for tag,_ in Controls(html).nodes].count('h1'))
                self.assertIn('aria-label="Breadcrumb"',html)
                self.assertNotIn('>Publication</h2>',html)
                self.assertNotIn('>Document</h2>',html)
                self.assertNotIn('<script',html)
            manuscript=(read/'index.html').read_text()
            self.assertLess(manuscript.index('</header>',manuscript.index('guavajam-reader-metadata')),manuscript.index('Authored methods.'))
            self.assertIn('href="../source.bundle" download',manuscript)
            note=(read/'supporting/note.html').read_text()
            self.assertIn('id="declared"',note)
            self.assertIn('href="note.citation.json" download',note)
            self.assertIn('Literal &lt;value&gt;',note)
            self.assertEqual(source,(read/'supporting/note.gfm').read_text())
            self.assertEqual([],list(output.rglob('*metadata.html')))

    def test_history_rows_include_verified_message_and_metadata_for_filtering(self):
        earlier = [('a' * 40, 'v1', '2025-06-08', 'Fix citations\n\nReviewed provenance notes.'),
                   ('b' * 40, 'v2', '2025-05-12', 'Review <attachments> & notes')]
        html = ''.join(_history_row(row, links_prefix='') for row in reversed(earlier))
        self.assertLess(html.index('v2</a>'), html.index('v1</a>'))
        self.assertIn('Review &lt;attachments&gt; &amp; notes', html)
        self.assertIn('Fix citations', html)
        self.assertIn('Reviewed provenance notes.', html)
        self.assertIn('<summary>Full commit message</summary>', html)
        self.assertIn('<time datetime="2025-06-08">2025-06-08</time>', html)
        self.assertIn('title="' + 'a' * 40 + '"', html)
        links = [attrs['href'] for tag, attrs in Controls(html).nodes if tag == 'a']
        self.assertEqual([revision + '/read/index.html' for revision, _, _, _ in reversed(earlier)], links)
        for revision, _, date, _ in earlier:
            self.assertIn('<time datetime="' + date + '">' + date + '</time>', html)
            self.assertIn('<code title="' + revision + '">' + revision[:12] + '</code></p>', html)
        self.assertNotIn('listing.js', html)




if __name__ == '__main__':
    unittest.main()
