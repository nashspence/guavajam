"""Reader citation downloads are gated by verified source permalinks and roles."""
from html.parser import HTMLParser
import unittest
from unittest.mock import patch
from a_guavajam_static_website_generator.icons import link_icon
from a_guavajam_static_website_generator.citation_downloads import add_passage_links
from a_guavajam_static_website_generator.citation_routes import passage_json, relative_href
from guavajam.catalog import CatalogError

class CitationDownloadTests(unittest.TestCase):
    def test_document_local_routes_do_not_depend_on_host_cwd(self):
        cases = [('index.html', 'cite/passage/main.json', 'cite/passage/main.json'),
                 ('supporting/note.html', 'supporting/note.cite/passage/main.json', 'note.cite/passage/main.json')]
        for cwd in ('/', '/state', '/home/runner/work/guavajam/guavajam'):
            with patch('os.getcwd', return_value=cwd):
                for view, target, expected in cases:
                    self.assertEqual(target, passage_json(view, 'main'))
                    self.assertEqual(expected, relative_href(view, target))
        self.assertNotEqual(passage_json('index.html', 'main'), passage_json('supporting/note.html', 'main'))

    def test_media_actions_require_distinct_verified_permalinks(self):
        row = ('<ul class="guavajam-media-linkline"><li><a class="guavajam-permalink" '
               'data-guavajam-media-target="video" href="#movie">Video permalink</a></li>'
               '<li><a class="guavajam-permalink" data-guavajam-media-target="transcript" '
               'href="#words">Transcript permalink</a></li><li><a href="asset.mp4" download>Download</a></li></ul>')
        anchors = [{'anchor': 'movie', 'position': 0}, {'anchor': 'words', 'position': 1}]
        result = add_passage_links(row, 'index.html', anchors)
        self.assertIn('aria-label="Cite video (download JSON)"',result)
        self.assertIn('aria-label="Cite transcript (download JSON)"',result)
        self.assertLess(result.index('Cite video'),result.index('Cite transcript'))
        self.assertLess(result.index('Cite transcript'),result.index('Video permalink'))
        for invalid in (
            row.replace('href="#words"','href="#movie"'),
            row.replace('href="#words"','href="#missing"'),
            row.replace('data-guavajam-media-target="transcript"','data-guavajam-media-target="audio"'),
            row.replace('data-guavajam-media-target="transcript"',''),
            row.replace('class="guavajam-media-linkline"',''),
        ):
            with self.subTest(invalid=invalid), self.assertRaises(CatalogError):
                add_passage_links(invalid,'index.html',anchors)

    def test_media_action_scopes_require_exact_verified_roles(self):
        def row(scope, roles):
            links = ''.join(f'<li><a class="guavajam-permalink" data-guavajam-media-target="{role}" '
                            f'href="#{anchor}">{role}</a></li>' for role, anchor in roles)
            return f'<ul class="guavajam-media-linkline" data-guavajam-media-scope="{scope}">' + links + '</ul>'
        anchors = [{'anchor': 'figure', 'position': 0}, {'anchor': 'words', 'position': 1}]
        for scope, roles, count in (
            ('image-unanchored', [], 0),
            ('image-only', [('image','figure')], 1),
            ('code-only', [('code','figure')], 1),
            ('image-described', [('image','figure'),('description','words')], 2),
        ):
            with self.subTest(scope=scope):
                records = [record for record in anchors if record['anchor'] in dict(roles).values()]
                html = row(scope, roles)
                result = add_passage_links(html,'index.html',records)
                self.assertEqual(count,result.count('class="guavajam-passage-cite"'))
        for scope, roles in (
            ('image-described',[('image','figure')]),
            ('image-only',[('description','figure')]),
            ('image-unanchored',[('image','figure')]),
            ('av',[('image','figure')]),
            ('code-only', []),
            ('code-only', [('image','figure')]),
            ('code-only', [('code','figure'),('code','words')]),
            ('invalid',[]),
            ('image-described',[('image','figure'),('description','figure')]),
            ('image-described',[('image','figure'),('description','missing')]),
        ):
            with self.subTest(scope=scope, roles=roles), self.assertRaises(CatalogError):
                add_passage_links(row(scope,roles),'index.html',anchors)

    def test_reader_insertion_preserves_source_and_ignores_generated_ids(self):
        html = ('<html><body><h1 id="main">Source &amp; title '
                '<a href="#main" class="guavajam-permalink">¶</a></h1>\n'
                '<p id="generated">Footnote <a href="#generated" class="guavajam-permalink">¶</a></p>'
                '</body></html>')
        target = passage_json('supporting/note.html', 'main')
        result = add_passage_links(html, 'supporting/note.html',
                                   [{'anchor': 'main', 'position': 1}])
        expected = ('<a class="guavajam-passage-cite" lang="en" href="' +
                    relative_href('supporting/note.html', target) + '" '
                    'download type="application/json" data-guavajam-icon="" aria-label="Download passage citation (JSON): main" title="Download passage citation (JSON)">' + link_icon('file-json', 'Cite') + '</a>')
        self.assertEqual(html, result.replace(expected, ''))
        self.assertEqual(1, result.count('class="guavajam-passage-cite"'))
        with self.assertRaisesRegex(CatalogError, 'lost a declared source permalink'):
            add_passage_links(html, 'index.html', [{'anchor': 'missing', 'position': 0}])
        with self.assertRaisesRegex(CatalogError, 'duplicate generated source permalink'):
            add_passage_links(html.replace('</h1>', '<a href="#main" class="guavajam-permalink">¶</a></h1>'),
                              'index.html', [{'anchor': 'main', 'position': 0}])

