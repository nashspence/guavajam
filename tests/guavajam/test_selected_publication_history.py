"""Native characterization of explicit publication histories in software repos."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from guavajam.export_catalog import export
from guavajam.publication_commit import citation, verify
from guavajam.publication_protocol import discover
from guavajam.source_archive import bundle_revision
from guavajam_test_support.discovery_fixture import Publisher


PUBLICATION = 'refs/heads/guavajam'


class PublicationRefTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.publisher = Publisher(self.root / 'publisher', branch='main')

    def test_exact_ref_relocation_preserves_checkpoint_and_edition_identity(self):
        p = self.publisher
        first = p.revisions[0]
        output = self.root / 'catalog.json'
        export(p.repo, output, ref='refs/heads/main', **p.trust)
        before = output.read_bytes()
        record = verify(p.repo, first, online_media=False, **p.trust)
        first_citation = citation(record, 'opening')

        p.git('branch', 'guavajam', first)
        _, changed = export(p.repo, output, ref=PUBLICATION, **p.trust)
        self.assertFalse(changed)
        self.assertEqual(before, output.read_bytes())

        p.git('switch', 'guavajam')
        p.source('Field Notes', 'The clarified observation.')
        second = p.publish('Clarify the observation')
        _, changed = export(p.repo, output, ref=PUBLICATION, **p.trust)
        self.assertTrue(changed)
        current = json.loads(output.read_text())
        self.assertEqual([first, second], [e['revision'] for e in current['editions']])
        self.assertEqual(json.loads(before)['editions'], current['editions'][:1])
        self.assertEqual(first_citation, citation(verify(
            p.repo, first, online_media=False, **p.trust), 'opening'))
        self.assertEqual(first, p.git('rev-parse', 'main'))

    def test_missing_selected_ref_preserves_export_without_falling_back(self):
        p = self.publisher
        first = p.revisions[0]
        p.git('branch', 'guavajam', first)
        output = self.root / 'catalog.json'
        export(p.repo, output, ref=PUBLICATION, **p.trust)
        before = output.read_bytes()
        p.git('branch', '-D', 'guavajam')
        with self.assertRaises(ValueError):
            export(p.repo, output, ref=PUBLICATION, **p.trust)
        self.assertEqual(before, output.read_bytes())
        self.assertEqual(first, p.git('rev-parse', 'main'))

    def test_non_content_tip_advances_checkpoint_without_creating_an_edition(self):
        p = self.publisher
        first = p.revisions[0]
        p.git('switch', '-qc', 'guavajam')
        output = self.root / 'catalog.json'
        export(p.repo, output, ref=PUBLICATION, **p.trust)
        previous = json.loads(output.read_text())
        (p.repo / 'README.md').write_text('Publication administration.\n')
        p.git('add', 'README.md')
        p.git('commit', '--no-gpg-sign', '-qm', 'Update administration')
        tip = p.git('rev-parse', 'HEAD')
        _, changed = export(p.repo, output, ref=PUBLICATION, **p.trust)
        current = json.loads(output.read_text())
        self.assertTrue(changed)
        self.assertEqual(tip, current['tip'])
        self.assertEqual(previous['editions'], current['editions'])
        accepted = output.read_bytes()
        p.git('reset', '--hard', first)
        with self.assertRaisesRegex(ValueError, 'first-parent'):
            export(p.repo, output, ref=PUBLICATION, **p.trust)
        self.assertEqual(accepted, output.read_bytes())

    def test_worktree_discovery_and_bundle_exclude_unrelated_software(self):
        p = self.publisher
        (p.repo / 'implementation.py').write_text('raise AssertionError("must not execute")\n')
        p.git('add', 'implementation.py')
        p.git('commit', '--no-gpg-sign', '-qm', 'Implement the project')
        software = p.git('rev-parse', 'HEAD')
        p.git('tag', 'v1.0.0', software)

        p.git('switch', '--orphan', 'guavajam')
        p.source('Project Documentation',
                 'The contract describes [this software revision]'
                 '(https://github.com/example/project/tree/' + software + ').')
        first = p.publish('Publish the public contract')
        p.git('switch', '-qc', 'documentation-draft')
        p.source('Project Documentation', 'An unaccepted signed draft.')
        draft = p.publish('Prepare clarification')
        p.git('switch', 'guavajam')

        worktree = self.root / 'software-checkout'
        p.git('worktree', 'add', '--detach', str(worktree), software)
        catalog, _ = discover(worktree, ref=PUBLICATION, **p.trust)
        self.assertEqual([first], [e['revision'] for e in catalog['editions']])
        self.assertEqual(first, catalog['tip'])
        self.assertEqual(draft, verify(p.repo, draft, online_media=False,
                                       **p.trust)['revision'])

        bundle = self.root / 'publication.bundle'
        refs_before = p.git('show-ref')
        bundle_revision(worktree, first, bundle)
        self.assertEqual(refs_before, p.git('show-ref'))
        restored = self.root / 'restored.git'
        p.git('clone', '--bare', '--quiet', str(bundle), str(restored))
        restored_catalog, _ = discover(restored, ref='refs/heads/publication',
                                       **p.trust)
        self.assertEqual(catalog, restored_catalog)
        for excluded in (software, draft):
            self.assertNotEqual(0, subprocess.run(
                ['git', 'cat-file', '-e', excluded], cwd=restored,
                env=p.env, capture_output=True, check=False).returncode)
        self.assertEqual(software, p.git('rev-parse', 'v1.0.0'))
        p.git('worktree', 'remove', str(worktree))

    def test_accepted_tip_must_remain_first_parent_after_ref_relocation(self):
        p = self.publisher
        first = p.revisions[0]
        p.git('switch', '-qc', 'guavajam')
        p.source('Field Notes', 'Second observation.')
        second = p.publish('Second edition')
        previous, _ = discover(p.repo, ref=PUBLICATION, **p.trust)
        p.git('switch', '-qc', 'alternative', first)
        (p.repo / 'README.md').write_text('A different integration line.\n')
        p.git('add', 'README.md')
        p.git('commit', '--no-gpg-sign', '-qm', 'Alternate integration')
        p.git('merge', '--no-ff', '-S', '-m', 'Demote previous tip', 'guavajam')
        p.git('branch', '-f', 'guavajam', 'HEAD')
        p.git('merge-base', '--is-ancestor', second, 'guavajam')
        with self.assertRaisesRegex(ValueError, 'first-parent'):
            discover(p.repo, ref=PUBLICATION, previous=previous, **p.trust)


if __name__ == '__main__':
    unittest.main(verbosity=2)
