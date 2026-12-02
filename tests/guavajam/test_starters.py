"""Bootstrap is a one-time GitHub setup, not a recurring publication operation."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import yaml
from guavajam import bootstrap

REF = '3c3ee519a5b4a5201a79074bd2e0fb0a7c017048'


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.key = self.root / 'test-key'
        subprocess.run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-f', str(self.key)], check=True)
        self.signers = self.root / 'allowed-signers'
        self.signers.write_text('publisher ' + (self.root / 'test-key.pub').read_text())
        self.gitconfig = self.root / 'gitconfig'
        for key, value in [('user.name', 'Example Publisher'), ('user.email', 'publisher@example.org'),
                           ('gpg.format', 'ssh'), ('user.signingkey', str(self.key))]:
            subprocess.run(['git', 'config', '--file', str(self.gitconfig), key, value], check=True)
        env = {**os.environ, 'GIT_CONFIG_GLOBAL': str(self.gitconfig), 'GIT_CONFIG_SYSTEM': os.devnull}
        self.override = patch.dict(os.environ, env); self.override.start(); self.addCleanup(self.override.stop)

    def env_file(self, kind='work'):
        settings = self.root / ('settings-' + kind + '.env')
        rows = ['GUAVAJAM_REPO=example/' + ('field-notes' if kind == 'work' else 'collection'),
                'GUAVAJAM_TOOL_REF=' + REF, 'GH_TOKEN=local-bootstrap-token']
        if kind == 'work':
            rows += ['GUAVAJAM_TITLE="Field Notes"', 'GUAVAJAM_AUTHOR="Example Author"',
                     'GUAVAJAM_ALLOWED_SIGNERS=' + str(self.signers)]
        settings.write_text('\n'.join(rows) + '\n')
        return settings

    def test_bootstrap_creates_unpublished_draft_and_no_work_commands(self):
        destination = self.root / 'field-notes'
        bootstrap.bootstrap(self.env_file(), destination, local=True)
        source = destination / 'content/manuscript.md'
        fields = yaml.safe_load(source.read_text().split('---', 2)[1])
        self.assertEqual('Field Notes', fields['title'])
        self.assertFalse({'slug', 'status', 'edition', 'published'} & fields.keys())
        self.assertFalse((destination / 'Makefile').exists())
        self.assertFalse((destination / '.env').exists())
        self.assertFalse((destination / 'guavajam.json').exists())
        workflow = subprocess.check_output(['git', 'show', 'main:.github/workflows/verify.yml'], cwd=destination).decode()
        self.assertIn(REF, workflow)
        self.assertIn('mise where pandoc', workflow)
        self.assertIn('secrets.GUAVAJAM_ALLOWED_SIGNERS', workflow)
        self.assertNotIn('local-bootstrap-token', workflow)
        self.assertEqual('1', subprocess.check_output(['git', 'rev-list', '--count', 'main'], cwd=destination).decode().strip())
        self.assertNotIn('content/manuscript.md', subprocess.check_output(['git', 'ls-files'], cwd=destination).decode())
        self.assertIn('content/manuscript.md', subprocess.check_output(['git', 'status', '--porcelain', '--untracked-files=all'], cwd=destination).decode())
        self.assertNotIn('GuavaJam-Publication', source.read_text())
        with self.assertRaises(bootstrap.BootstrapError):
            bootstrap.bootstrap(self.env_file(), destination, local=True)

    def test_live_provisioning_sets_secret_before_publishing_main_and_pages_after_state(self):
        upstream = self.root / 'origin.git'
        subprocess.run(['git', 'init', '--bare', '-q', str(upstream)], check=True)
        commands = []
        original = bootstrap.command

        def fake(*args, **kw):
            if args[0] == 'gh':
                commands.append((args, kw.get('data')))
                if args[1:3] == ('repo', 'create'):
                    original('git', 'remote', 'add', 'origin', str(upstream), cwd=Path(args[-3]))
                return ''
            return original(*args, **kw)
        # gh is mocked, but both Git branches and signed commits are real objects.
        with patch('guavajam.bootstrap.command', side_effect=fake):
            bootstrap.bootstrap(self.env_file(), self.root / 'field-notes', local=False)
        self.assertEqual(['repo', 'secret'], [args[1] for args, _ in commands])
        self.assertEqual(self.signers.read_text(), commands[-1][1])
        self.assertIn(REF, subprocess.check_output(['git', 'show', 'main:.github/workflows/verify.yml'], cwd=self.root / 'field-notes').decode())
        self.assertIn('refs/heads/main', subprocess.check_output(['git', '--git-dir=' + str(upstream), 'show-ref']).decode())

    def test_no_shell_evaluation_or_unpinned_tool_ref(self):
        envfile = self.env_file()
        envfile.write_text(envfile.read_text().replace(REF, 'main'))
        with self.assertRaisesRegex(ValueError, 'pinned'):
            bootstrap.bootstrap(envfile, self.root / 'fail', local=True)
        self.assertFalse((self.root / 'fail').exists())
        envfile.write_text('GUAVAJAM_REPO=owner/repo\nTOKEN=$(whoami)\n')
        with self.assertRaisesRegex(ValueError, 'literal'):
            bootstrap.dotenv(envfile)

    def test_resources_need_neither_git_nor_optional_view(self):
        destination = self.root / 'credentials.env'
        result = subprocess.run([sys.executable, '-m', 'guavajam', 'resources',
                                 'credentials', '--output', str(destination)], cwd=self.root,
                                capture_output=True, text=True)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertTrue(destination.is_file())
        self.assertEqual(0o600, destination.stat().st_mode & 0o777)
        removed = subprocess.run([sys.executable, '-m', 'guavajam', 'new-work'], cwd=self.root,
                                 capture_output=True)
        self.assertNotEqual(0, removed.returncode)


if __name__ == '__main__':
    unittest.main(verbosity=2)
