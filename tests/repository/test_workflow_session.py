"""A workflow receipt must not attribute uncommitted executable code to a Git tree."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from workflow_session import software


class WorkflowSourceTests(unittest.TestCase):
    def test_dirty_or_untracked_source_is_not_a_clean_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            def git(*args):
                return subprocess.check_output(['git', '-c', 'user.name=Fixture',
                    '-c', 'user.email=fixture@example.invalid', '-c', 'commit.gpgsign=false', *args],
                    cwd=root, stderr=subprocess.DEVNULL, text=True).strip()
            git('init', '-q')
            path = root / 'fixture.py'
            path.write_text('pass\n')
            git('add', 'fixture.py')
            git('commit', '-qm', 'Native fixture')
            self.assertEqual(software(root), {'revision':git('rev-parse','HEAD'),
                                              'tree':git('rev-parse','HEAD^{tree}')})
            path.write_text('raise RuntimeError()\n')
            with self.assertRaisesRegex(ValueError, 'exact clean'):
                software(root)
            path.write_text('pass\n')
            (root / 'untracked.py').write_text('pass\n')
            with self.assertRaisesRegex(ValueError, 'exact clean'):
                software(root)
