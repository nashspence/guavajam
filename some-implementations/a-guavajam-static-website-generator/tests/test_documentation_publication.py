"""Render an ordinary signed documentation work from its explicit publication ref."""
import json
from pathlib import Path
import tempfile
import unittest

from a_guavajam_static_website_generator.site import build_site
from guavajam_test_support.discovery_fixture import Publisher


class DocumentationPublicationTests(unittest.TestCase):
    def test_independent_work_renders_pinned_software_and_supporting_citations(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        p = Publisher(root / 'publisher', branch='main')
        software = p.revisions[0]
        p.git('tag', 'v1.0.0', software)

        p.git('switch', '--orphan', 'guavajam')
        p.source('Project Documentation',
                 'See [the public contract](supporting/contract.md#obligation) and '
                 '[the exact software revision](https://github.com/example/project/tree/'
                 + software + ').')
        supporting = p.repo / 'content/supporting'
        supporting.mkdir()
        (supporting / 'contract.md').write_text(
            '---\ntitle: Public contract\n---\n\n<a name="obligation"></a>\n\n'
            'Every accepted edition preserves its exact committed source.\n')
        first = p.publish('Publish the contract')
        p.source('Project Documentation',
                 'See [the clarified contract](supporting/contract.md#obligation).')
        second = p.publish('Clarify the introduction')

        p.git('switch', 'main')
        output = root / 'site'
        manifest = build_site(p.repo, output, ref='refs/heads/guavajam',
                              **p.trust)
        self.assertEqual([first, second], manifest['publications'])
        self.assertEqual(second, manifest['tip'])
        self.assertFalse((output / 'editions' / software).exists())
        self.assertEqual([first, second], [e['revision'] for e in json.loads(
            (output / 'CATALOG.json').read_text())['editions']])
        for revision in (first, second):
            reader = output / 'editions' / revision / 'read'
            self.assertIn('supporting/contract.html#obligation',
                          (reader / 'index.html').read_text())
            self.assertIn('id="obligation"',
                          (reader / 'supporting/contract.html').read_text())
            source = reader / 'supporting/contract.gfm'
            self.assertEqual(p.git('show', revision + ':content/supporting/contract.md'),
                             source.read_text().strip())
            record = json.loads(source.with_suffix('.citation.json').read_text())
            self.assertEqual(revision, record['revision'])
            self.assertEqual('content/supporting/contract.md', record['document'])
        self.assertIn(software, (output / 'editions' / first / 'read/index.html').read_text())
        self.assertEqual(software, p.git('rev-parse', 'v1.0.0'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
