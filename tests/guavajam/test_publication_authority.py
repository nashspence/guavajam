"""Independent software history, unsigned initialization and publication custody."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import yaml
from unittest.mock import patch

from guavajam import bootstrap
from guavajam.asset_policy import AssetError
from guavajam.asset_workflow import branch_name, retire
from guavajam.check_publications import incoming
from guavajam.configure_asset_maintenance import configure
from guavajam.manage_assets import retained_assets
from guavajam.publication_protocol import discover
from guavajam_test_support.discovery_fixture import Draft, Publisher


class PublicationAuthorityTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def test_default_authority_ignores_software_checkout_and_signed_drafts(self):
        p = Publisher(self.root / 'publisher')
        accepted = p.revisions[0]
        p.git('switch', '-qc', 'draft')
        p.source('Draft', 'Valid but unaccepted source.')
        draft = p.publish()
        p.git('switch', '--orphan', 'main')
        (p.repo / 'implementation.py').write_text('raise AssertionError("source must stay inert")\n')
        p.git('add', '.'); p.git('commit', '--no-gpg-sign', '-qm', 'Software')
        catalog, _ = discover(p.repo, **p.trust)
        self.assertEqual([accepted], [e['revision'] for e in catalog['editions']])
        self.assertNotIn(draft, incoming(p.repo, None))
        self.assertEqual([accepted], incoming(p.repo, None))

    def test_attachment_preserves_dirty_software_refs_tags_and_configuration(self):
        software = Draft(self.root / 'software', branch='main')
        software.git('tag', 'v1.0.0')
        (software.repo / 'README.md').write_text('Uncommitted software edit.\n')
        before = {key: software.git(*args) for key, args in {
            'refs': ('show-ref',), 'config': ('config', '--local', '--list'),
            'status': ('status', '--porcelain'), 'index': ('write-tree',)}.items()}
        settings = self.root / 'work.env'
        settings.write_text('GUAVAJAM_TITLE=Documentation\nGUAVAJAM_AUTHOR=Example Author\n')
        work = bootstrap.attach(settings, software.repo, self.root / 'documentation')
        self.assertEqual('refs/heads/guavajam', software.git('-C', str(work), 'symbolic-ref', 'HEAD'))
        self.assertTrue((work / 'content/manuscript.md').is_file())
        self.assertFalse((work / '.github').exists())
        self.assertFalse((work / 'README.md').exists())
        for key, args in {'refs': ('show-ref',), 'config': ('config', '--local', '--list'),
                          'status': ('status', '--porcelain'), 'index': ('write-tree',)}.items():
            self.assertEqual(before[key], software.git(*args), key)
        self.assertNotEqual(0, subprocess.run(['git', 'show-ref', '--verify', 'refs/heads/guavajam'],
                                             cwd=work, capture_output=True).returncode)
        with self.assertRaises(ValueError):
            discover(work, allowed_signers=self.root / 'absent-signers')

    def test_new_work_needs_no_signing_configuration_or_signer_policy(self):
        config = self.root / 'gitconfig'
        config.write_text('[user]\nname = Author\nemail = author@example.test\n[commit]\ngpgsign = true\n[user]\nsigningkey = nonexistent\n')
        settings = self.root / 'work.env'
        settings.write_text('GUAVAJAM_REPO=example/docs\nGUAVAJAM_TOOL_REF=' + 'a'*40 +
                            '\nGUAVAJAM_TITLE=Documentation\nGUAVAJAM_AUTHOR=Example Author\n')
        with patch.dict(os.environ, {'GIT_CONFIG_GLOBAL': str(config), 'GIT_CONFIG_SYSTEM': os.devnull}):
            work = bootstrap.bootstrap(settings, self.root / 'work', local=True)
        self.assertEqual('refs/heads/guavajam', subprocess.check_output(
            ['git', 'symbolic-ref', 'HEAD'], cwd=work, text=True).strip())
        administrative = subprocess.check_output(['git', 'cat-file', 'commit', 'main'], cwd=work)
        self.assertNotIn(b'\ngpgsig ', administrative)
        self.assertTrue((work / 'content/manuscript.md').is_file())
        self.assertNotIn('content/manuscript.md', subprocess.check_output(['git', 'ls-files'], cwd=work, text=True))
        self.assertNotEqual(0, subprocess.run(['git', 'show-ref', '--verify', 'refs/heads/guavajam'],
                                             cwd=work, capture_output=True).returncode)

    def test_retention_includes_removed_historical_publication_assets(self):
        p = Publisher(self.root / 'publisher')
        digest = 'ab'*32
        p.source('Documentation', 'Historical asset https://assets.example.test/sha256/' + digest + '.svg')
        p.publish()
        p.source('Documentation', 'The current edition no longer references the image.')
        publication = p.publish()
        p.git('switch', '--orphan', 'main')
        (p.repo / 'software.py').write_text('raise AssertionError("do not execute")\n')
        p.git('add', '.'); p.git('commit', '--no-gpg-sign', '-qm', 'Software')
        main = p.git('rev-parse', 'HEAD')
        remote = self.root / 'remote.git'
        p.git('init', '--bare', '-q', str(remote))
        p.git('remote', 'add', 'origin', str(remote))
        p.git('push', '-q', 'origin', 'main', 'guavajam')
        with patch('guavajam.manage_assets.remote_roots', return_value={
                'branch:main': main, 'branch:guavajam': publication}):
            self.assertIn(digest, retained_assets(p.repo, 'example/software'))

    def test_retirement_protects_publication_administration_and_default_branches(self):
        for name in ['guavajam', 'main']:
            with self.assertRaises(AssetError):
                branch_name(self.root, name)
        with patch('guavajam.asset_workflow.gh', return_value=json.dumps({'default_branch': 'trunk'})), \
             self.assertRaises(AssetError):
            retire(self.root, 'example/software', 'trunk', 'a'*40, 'fixture')

    def test_maintenance_grant_cannot_bypass_publication_deletion_or_rewind_protection(self):
        app = {'id': 123, 'permissions': {'contents': 'write', 'metadata': 'read'}}
        metadata = {'default_branch': 'trunk', 'delete_branch_on_merge': False}
        def gh(*args):
            return json.dumps(app if args[-1].startswith('apps/') else metadata)
        def rule(ref, kinds):
            return {'name': ref, 'target': 'branch', 'enforcement': 'active', 'bypass_actors': [],
                    'conditions': {'ref_name': {'include': [ref], 'exclude': []}},
                    'rules': [{'type': kind} for kind in kinds]}
        good = [rule('refs/heads/main', ['deletion']), rule('refs/heads/trunk', ['deletion']),
                rule('refs/heads/guavajam', ['deletion', 'non_fast_forward'])]
        with patch('guavajam.configure_asset_maintenance.gh', side_effect=gh), \
             patch('guavajam.configure_asset_maintenance.pages', return_value=[{'id': i} for i in range(3)]), \
             contextlib.redirect_stdout(io.StringIO()):
            for kinds in [[], ['deletion'], ['non_fast_forward'], ['deletion', 'non_fast_forward']]:
                rules = good[:2] + [rule('refs/heads/guavajam', kinds)]
                with patch('guavajam.configure_asset_maintenance.api', side_effect=lambda repo, path: rules[int(path.rsplit('/', 1)[-1])]):
                    if len(kinds) == 2:
                        configure('example/software', 'fixture')
                    else:
                        with self.assertRaises(AssetError):
                            configure('example/software', 'fixture')

    def test_administrative_driver_is_pinned_and_draft_checks_have_no_publisher_policy(self):
        workflow = yaml.safe_load(bootstrap.from_template('verify-work.yml', 'a'*40))
        triggers = workflow.get('on', workflow.get(True))
        self.assertEqual({'workflow_dispatch', 'schedule'}, set(triggers))
        self.assertEqual({'contents': 'read'}, workflow['permissions'])
        job = workflow['jobs']['verify']
        self.assertEqual("github.ref == 'refs/heads/main'", job['if'])
        source, tool = [step for step in job['steps'] if step.get('uses', '').startswith('actions/checkout@')]
        self.assertEqual('publication-source', source['with']['path'])
        self.assertFalse(source['with']['persist-credentials'])
        self.assertEqual('a'*40, tool['with']['ref'])
        self.assertFalse(tool['with']['persist-credentials'])
        checks = [step for step in job['steps'] if step.get('working-directory') == 'publication-source']
        self.assertEqual(2, len(checks))
        self.assertNotIn('env', checks[0])
        self.assertEqual('../.guavajam-tool/.venv/bin/guavajam validate-sources', checks[0]['run'])
        self.assertEqual("inputs.revision == ''", checks[1]['if'])
        self.assertEqual({'ALLOWED_SIGNERS'}, set(checks[1]['env']))
        self.assertTrue(all('cd .guavajam-tool' in step['run'] for step in job['steps']
                            if 'mise' in step.get('run', '')))
