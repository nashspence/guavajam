"""A workflow receipt must not attribute uncommitted executable code to a Git tree."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from workflow_session import session, software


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


class PosixSessionTests(unittest.TestCase):
    def test_persistent_state_and_expected_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            result = session([
                ('setup', 'VALUE="with space"\nmkdir child\ncd child'),
                ('input', "printf '%s' 'Path: ' >&2\nIFS= read -r INPUT"),
                ('rollback', 'printf "rejected\\n" >&2\nfalse'),
                ('retained', 'printf "%s\\n" "$VALUE" "$INPUT"\npwd'),
            ], root / 'record', cwd=root,
                inputs={'input': '  path with \\backslash  \n'},
                expected_status={'rollback': 1}, state_names=['VALUE', 'INPUT'])
            self.assertEqual(result['exit_code'], 0, result)
            self.assertEqual([row['exit_code'] for row in result['steps']], [0, 0, 1, 0])
            self.assertEqual(result['steps'][1]['stderr'], 'Path: ')
            self.assertEqual(result['steps'][2]['stderr'], 'rejected\n')
            self.assertEqual(result['state'], {'VALUE': 'with space', 'INPUT': '  path with \\backslash  '})
            self.assertEqual(result['steps'][-1]['stdout'],
                             'with space\n  path with \\backslash  \n' + str(root / 'child') + '\n')

    def test_mid_cell_failure_is_not_hidden_by_later_success(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            result = session([
                ('failure', 'printf "before\\n"\nfalse\nprintf "not reached\\n"'),
                ('later', 'printf "not reached\\n"'),
            ], root / 'record', cwd=root)
            self.assertNotEqual(result['exit_code'], 0)
            self.assertEqual(result['steps'][0]['exit_code'], 1)
            self.assertEqual(result['steps'][0]['stdout'], 'before\n')
            self.assertIsNone(result['steps'][1]['exit_code'])

    def test_expected_failure_stops_its_cell_and_preserves_parent_state(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            result = session([
                ('setup', 'VALUE=parent'),
                ('reject', 'VALUE=child\nfalse\nprintf "not reached\\n"'),
                ('next', 'printf "%s\\n" "$VALUE"'),
            ], root / 'record', cwd=root, expected_status={'reject': 1}, state_names=['VALUE'])
            self.assertEqual(result['exit_code'], 0, result)
            self.assertEqual(result['steps'][1]['stdout'], '')
            self.assertEqual(result['steps'][2]['stdout'], 'parent\n')

    def test_wrong_expected_status_and_incomplete_run_fail(self):
        for cells, expected in [
                ([('wrong', 'true')], {'wrong': 1}),
                ([('early', 'exit 0'), ('unexecuted', 'true')], {}),
        ]:
            with self.subTest(cells=cells), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                result = session(cells, root / 'record', cwd=root, expected_status=expected)
                self.assertNotEqual(result['exit_code'], 0)
