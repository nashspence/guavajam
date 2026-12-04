"""Recorded workflow conditions and inert command custody."""
from pathlib import Path
import tempfile
import unittest

from workflow_search import ANCHORS, COMMANDS, check_guide, compatibility


class SearchWorkflowTests(unittest.TestCase):
    def test_condition_names_come_from_the_actual_distribution_and_machine(self):
        self.assertEqual({'os': 'ubuntu 24.04', 'architecture': 'x86-64', 'shell': Path('/bin/sh').resolve().name},
                         compatibility('ID=ubuntu\nVERSION_ID="24.04"\n', 'x86_64'))
        self.assertEqual({'os': 'debian 13', 'architecture': 'arm64', 'shell': Path('/bin/sh').resolve().name},
                         compatibility('ID=debian\nVERSION_ID="13"\n', 'aarch64'))
        with self.assertRaisesRegex(ValueError, 'name and version'):
            compatibility('ID=debian\n', 'x86_64')

    def test_candidate_commands_and_step_anchors_are_checked_as_data(self):
        with tempfile.TemporaryDirectory() as directory:
            guide = Path(directory) / 'content/supporting/guide-search.md'
            guide.parent.mkdir(parents=True)
            source = '---\ntitle: Browser search setup\nmetadata:\n  basis: authored\n---\n\n<a name="metadata"></a>\n\n'
            source += '\n\n'.join(f'<a name="{anchor}"></a>\n\n```sh\n{command}\n```'
                                  for anchor, command in zip(ANCHORS, COMMANDS)) + '\n'
            guide.write_text(source)
            check_guide(guide)
            # A command added to the guide has not acquired an execution record.
            guide.write_text(source + '\n<a name="extra"></a>\n\n```sh\nprintf unrecorded\n```\n')
            with self.assertRaisesRegex(ValueError, 'commands differ'):
                check_guide(guide)
            # A correct command under the wrong reader step cannot borrow evidence.
            guide.write_text(source.replace('name="check-node"', 'name="different-step"'))
            with self.assertRaisesRegex(ValueError, 'command anchor differs: check-node'):
                check_guide(guide)


if __name__ == '__main__':
    unittest.main()
