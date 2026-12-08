"""Native ref transport and retained URL authority, without public network access."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from a_guavajam_static_website_generator.index import prepare_source, update_index
from a_guavajam_static_website_generator.update import digest
from guavajam.publication_protocol import discover
from guavajam_test_support.discovery_fixture import Publisher


class PublicationTransportTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.p = Publisher(self.root / 'publisher')
        self.first = self.p.revisions[0]
        self.p.git('switch', '-qc', 'draft')
        self.p.source('Draft', 'An unaccepted signed change.')
        self.draft = self.p.publish()
        self.p.git('switch', '--orphan', 'software')
        (self.p.repo / 'software.py').write_text('raise AssertionError("must stay inert")\n')
        self.p.git('add', '.'); self.p.git('commit', '--no-gpg-sign', '-qm', 'Software')
        self.software = self.p.git('rev-parse', 'HEAD')
        self.p.git('tag', 'v1.0.0')
        self.p.git('switch', 'main')
        self.remote = self.root / 'remote.git'
        self.p.git('clone', '--bare', '-q', str(self.p.repo), str(self.remote))
        self.p.git('--git-dir', str(self.remote), 'symbolic-ref', 'HEAD', 'refs/heads/draft')
        self.url = 'https://publisher.example/work.git'
        self.enterContext(patch.dict(os.environ, {
            'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_SYSTEM': os.devnull,
            'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'url.' + self.remote.as_uri() + '.insteadOf',
            'GIT_CONFIG_VALUE_0': self.url}))

    def git(self, repo, *args):
        return subprocess.check_output(['git', *args], cwd=repo, stderr=subprocess.PIPE, text=True).strip()

    def test_fresh_cache_fetches_only_publication_ancestry_without_tags_or_checkout(self):
        root = self.root / 'fresh'; root.mkdir()
        repo = prepare_source(root, self.url)
        self.assertEqual(self.first, self.git(repo, 'rev-parse', 'refs/heads/main'))
        self.assertEqual('', self.git(repo, 'tag', '--list'))
        self.assertFalse((repo / 'content').exists())
        for excluded in [self.software, self.draft]:
            self.assertNotEqual(0, subprocess.run(['git', 'cat-file', '-e', excluded],
                                                 cwd=repo, capture_output=True).returncode)

    def test_old_cache_fetches_selected_ref_without_changing_identity_or_software_refs(self):
        root = self.root / 'old'; cache = root / '.sources' / digest(self.url.encode())
        cache.parent.mkdir(parents=True)
        subprocess.run(['git', 'clone', '--bare', '--single-branch', '--branch', 'software',
                        '--no-tags', self.url, str(cache)], capture_output=True, check=True)
        previous, _ = discover(self.p.repo, **self.p.trust)
        self.assertEqual(cache, prepare_source(root, self.url))
        catalog, _ = discover(cache, previous=previous, **self.p.trust)
        self.assertEqual(previous, catalog)
        self.assertEqual(self.software, self.git(cache, 'rev-parse', 'refs/heads/software'))
        self.assertEqual(self.software, self.p.git('rev-parse', 'v1.0.0'))

    def test_missing_ref_and_fresh_cache_rollback_preserve_active_url_checkpoint(self):
        index, trust, output = self.root / 'index.yaml', self.root / 'trust.yaml', self.root / 'output'
        index.write_text(json.dumps({'repositories': [self.url]}))
        trust.write_text(json.dumps({self.url: {'allowed_signers': str(self.p.allowed_signers)}}))
        update_index(index, trust, output)
        selected = os.readlink(output / 'current')
        state = output / 'current/../STATE.json'
        before = state.read_bytes()
        subprocess.run(['git', '--git-dir', str(self.remote), 'update-ref', '-d', 'refs/heads/main'], check=True)
        with self.assertRaises(ValueError):
            update_index(index, trust, output)
        self.assertEqual(selected, os.readlink(output / 'current'))
        self.assertEqual(before, state.read_bytes())
        subprocess.run(['git', '--git-dir', str(self.remote), 'update-ref', 'refs/heads/main', self.first], check=True)
        self.p.source('Field Notes', 'A second accepted observation.')
        second = self.p.publish()
        self.p.git('push', '-q', str(self.remote), 'main')
        update_index(index, trust, output)
        index.write_text(json.dumps({'repositories': []})); update_index(index, trust, output)
        selected = os.readlink(output / 'current'); before = state.read_bytes()
        cache = output / '.sources' / digest(self.url.encode())
        shutil.rmtree(cache)
        subprocess.run(['git', '--git-dir', str(self.remote), 'update-ref', 'refs/heads/main', self.first], check=True)
        index.write_text(json.dumps({'repositories': [self.url]}))
        with self.assertRaises(ValueError):
            update_index(index, trust, output)
        self.assertEqual(selected, os.readlink(output / 'current'))
        self.assertEqual(before, state.read_bytes())
        self.assertEqual(second, json.loads(before)['catalogs'][self.url]['tip'])
