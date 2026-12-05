"""Trusted minimal-container preparation uses the shared executable receipt contract."""
from pathlib import Path
import os
import subprocess
import tempfile
import unittest

from workflow_installation import BOOTSTRAP, IMAGE, INSTALL, OPTIONAL, PHASES, RESUME, prepare
from workflow_session import prepare_session, read_session


class InstallationWorkflowTests(unittest.TestCase):
    def test_prepared_cells_and_script_transitions_are_exact_posix_shell(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'recording'
            fixture, records = prepare(output, '1' * 40)
            self.assertEqual((57, 13, 10), (len(INSTALL), len(RESUME), len(OPTIONAL)))
            self.assertEqual([52, 5, 13, 10], [len(cells) for cells in PHASES.values()])
            self.assertEqual('1' * 40 + '\n', next((records / 'install').glob('*-choose-code.stdin')).read_text())
            for phase, cells in PHASES.items():
                driver = records / phase / 'session.sh'
                self.assertIn('/record/' + phase + '/', driver.read_text())
                for index, (anchor, source) in enumerate(cells, 1):
                    path = records / phase / (f'{index:02d}-' + anchor + '.sh')
                    self.assertEqual(source + '\n', path.read_text())
                    checked = subprocess.run(['/bin/sh', '-n', str(path)], capture_output=True, text=True)
                    self.assertEqual(0, checked.returncode, checked.stderr)
                checked = subprocess.run(['/bin/sh', '-n', str(driver)], capture_output=True, text=True)
                self.assertEqual(0, checked.returncode, checked.stderr)
            self.assertEqual('mise exec -- /bin/sh /record/installed/session.sh', dict(INSTALL)['environment-3'])
            self.assertEqual('mise exec -- /bin/sh /record/optional/session.sh', dict(RESUME)['resume-env-8'])
            self.assertEqual(BOOTSTRAP, (fixture / 'container.sh').read_text())
            checked = subprocess.run(['/bin/sh', '-n', str(fixture / 'container.sh')], capture_output=True, text=True)
            self.assertEqual(0, checked.returncode, checked.stderr)
            self.assertRegex(IMAGE, r'^ubuntu@sha256:[0-9a-f]{64}$')

    def test_revision_selection_precedes_all_preparation(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'recording'
            with self.assertRaisesRegex(ValueError, 'full software revision'):
                prepare(output, 'main')
            self.assertFalse(output.exists())

    def test_shared_recorder_survives_relocated_container_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            physical, mounted = root / 'physical', root / 'mounted'
            cells = [('set', 'VALUE="space and \\backslash"'), ('read', 'printf "%s\\n" "$VALUE"')]
            driver = prepare_session(cells, physical, execution_directory=mounted, state_names=['VALUE'])
            mounted.symlink_to(physical, target_is_directory=True)
            result = subprocess.run(['/bin/sh', str(driver)], cwd=root, env={'PATH': os.defpath},
                                    capture_output=True, text=True)
            record = read_session(cells, physical, result.returncode, stdout=result.stdout,
                                  stderr=result.stderr, state_names=['VALUE'])
            self.assertEqual(0, record['exit_code'], record)
            self.assertEqual({'VALUE': 'space and \\backslash'}, record['state'])
            self.assertEqual('space and \\backslash\n', record['steps'][1]['stdout'])
            self.assertEqual([0, 0], [step['exit_code'] for step in record['steps']])


if __name__ == '__main__':
    unittest.main(verbosity=2)
