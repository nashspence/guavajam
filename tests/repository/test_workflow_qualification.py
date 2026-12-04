"""Workflow evidence is complete, condition-matched inert data with retained byte custody."""
from copy import deepcopy
from pathlib import Path
import hashlib
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import workflow_qualification as qualification
import documentation_reference as reference


class WorkflowQualificationTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.docs = self.root / 'documentation'
        (self.docs / 'content/supporting').mkdir(parents=True)
        self.environment = dict(qualification.RETAINED_ENVIRONMENT)
        self.software = {'revision': '1' * 40, 'tree': '2' * 40}
        self.name = 'guide-example.md'
        self.command = "printf 'hello\\n'"
        self.write_guide(self.name, reference.block('run', '```sh\n' + self.command + '\n```'))
        self.receipt = {'schema': qualification.EXERCISE_SCHEMA, 'software': self.software,
                        'environment': self.environment,
                        'workflows': {self.name: {'steps': [self.step()],
                            'checks': [{'name': 'greeting', 'passed': True,
                                        'observation': {'stdout': 'hello\n'}}]}}}
        self.index = {'schema': qualification.INDEX_SCHEMA, 'software': self.software,
                      'workflows': {self.name: {'kind': 'exercise', 'environment': self.environment,
                                               'receipt': 'exercise.json', 'workflow': self.name}}}
        self.save()

    def step(self, **changes):
        return {'anchor': 'run', 'command': self.command, 'exit_code': 0,
                'stdout': 'hello\n', 'stderr': '', **changes}

    def write_guide(self, name, body, **changes):
        metadata = {'type': 'workflow', 'component': 'guavajam', 'basis': 'authored',
                    **self.environment, **changes}
        path = self.docs / 'content/supporting' / name
        path.write_text(reference.document_frontmatter(name, metadata=metadata.items())
                        + '<a name="metadata"></a>\n\n' + body.rstrip() + '\n')
        return path

    def save(self):
        raw = reference.encoded(self.receipt)
        (self.root / 'exercise.json').write_bytes(raw)
        for case in self.index['workflows'].values():
            if case['kind'] == 'exercise':
                case['receipt_sha256'] = hashlib.sha256(raw).hexdigest()
        (self.root / 'index.json').write_bytes(reference.encoded(self.index))

    def check(self):
        return qualification.check_workflows(self.docs, self.root / 'index.json')

    def test_complete_record_binds_source_and_receipt_without_executing_candidate_commands(self):
        marker = self.root / 'candidate-executed'
        command = 'touch ' + str(marker)
        path = self.write_guide(self.name, reference.block('run', '```sh\n' + command + '\n```'))
        self.receipt['workflows'][self.name]['steps'] = [self.step(command=command)]
        self.save()
        report = self.check()
        self.assertFalse(marker.exists())
        case = report['workflows'][self.name]
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), case['source_sha256'])
        self.assertEqual(hashlib.sha256((self.root / 'exercise.json').read_bytes()).hexdigest(), case['receipt_sha256'])
        self.assertEqual(self.environment, case['environment'])
        self.assertEqual(1, case['steps'])
        self.assertIn('claims still require review', report['scope'])

    def test_missing_extra_or_relabelled_workflows_cannot_bypass_complete_coverage(self):
        original = deepcopy(self.index)
        for change in ('missing', 'extra', 'wrong-workflow'):
            with self.subTest(change=change):
                self.index = deepcopy(original)
                if change == 'missing':
                    del self.index['workflows'][self.name]
                elif change == 'extra':
                    self.index['workflows']['guide-unwritten.md'] = deepcopy(original['workflows'][self.name])
                else:
                    self.index['workflows'][self.name]['workflow'] = 'guide-somewhere-else.md'
                self.save()
                with self.assertRaisesRegex(ValueError, 'every workflow|identify this workflow'):
                    self.check()

    def test_conditions_must_agree_across_document_case_and_record(self):
        original = deepcopy(self.receipt)
        for location in ('document', 'record', 'extra-axis'):
            with self.subTest(location=location):
                self.receipt = deepcopy(original)
                self.write_guide(self.name, reference.block('run', '```sh\n' + self.command + '\n```'),
                                 os='debian 13' if location == 'document' else 'ubuntu 24.04')
                if location == 'record':
                    self.receipt['workflows'][self.name]['environment'] = {**self.environment, 'os': 'debian 13'}
                elif location == 'extra-axis':
                    self.receipt['environment'] = {**self.environment, 'storage': 'seaweedfs 4.53'}
                self.save()
                with self.assertRaisesRegex(ValueError, 'differs from its evidence|differ from declared compatibility'):
                    self.check()

    def test_command_order_anchors_status_and_streams_belong_to_the_record(self):
        original = deepcopy(self.receipt)
        alternatives = [self.step(command='true'), self.step(anchor='another'), self.step(exit_code=1),
                        self.step(exit_code=True), self.step(stdout=None), self.step(expected_exit_code=1)]
        for step in alternatives:
            with self.subTest(step=step):
                self.receipt = deepcopy(original)
                self.receipt['workflows'][self.name]['steps'] = [step]
                self.save()
                with self.assertRaisesRegex(ValueError, 'command cells differ|unexpected status|missing output streams'):
                    self.check()
        self.receipt = deepcopy(original)
        self.receipt['software'] = {'revision': '3' * 40, 'tree': '4' * 40}
        self.save()
        with self.assertRaisesRegex(ValueError, 'software differs'):
            self.check()

    def test_manual_review_requires_concrete_checks_and_receipt_bytes_cannot_change(self):
        self.write_guide(self.name, reference.block('review', 'Compare the selected source and retained evidence.'))
        self.receipt['workflows'][self.name]['steps'] = []
        original = deepcopy(self.receipt)
        for checks in ([], [{'name': 'review', 'passed': True}],
                       [{'name': 'review', 'passed': True, 'observation': ' '}],
                       [{'name': 'review', 'passed': False, 'observation': 'A source mismatch was found.'}]):
            with self.subTest(checks=checks):
                self.receipt = deepcopy(original)
                self.receipt['workflows'][self.name]['checks'] = checks
                self.save()
                with self.assertRaisesRegex(ValueError, 'successful named checks with retained observations'):
                    self.check()
        self.receipt = deepcopy(original)
        self.save()
        self.assertEqual(0, self.check()['workflows'][self.name]['steps'])
        with (self.root / 'exercise.json').open('ab') as stream:
            stream.write(b'\n')
        with self.assertRaisesRegex(ValueError, 'SHA-256 differs'):
            self.check()

    def test_only_native_first_work_rollback_can_record_exit_one(self):
        source = (ROOT / 'tests/repository/first_work.sh').read_text()
        command = source.split('# cell rollback\n', 1)[1].split('# cell unchanged\n', 1)[0].rstrip('\n')
        (self.docs / 'content/supporting' / self.name).unlink()
        self.write_guide('guide-compose.md', reference.block('rollback', '```bash\n' + command + '\n```'))
        case = self.index['workflows'].pop(self.name)
        record = self.receipt['workflows'].pop(self.name)
        case['workflow'] = 'guide-compose.md'
        self.index['workflows']['guide-compose.md'] = case
        record['steps'] = [self.step(anchor='rollback', command=command, exit_code=1)]
        self.receipt['workflows']['guide-compose.md'] = record
        self.save()
        self.assertEqual(1, self.check()['workflows']['guide-compose.md']['steps'])
        record['steps'][0]['exit_code'] = 0
        self.save()
        with self.assertRaisesRegex(ValueError, 'unexpected status'):
            self.check()

    def test_retained_evidence_preserves_every_command_expectation_and_quotation(self):
        (self.docs / 'content/supporting' / self.name).unlink()
        body = ''.join(reference.block('step-' + str(number),
            "1. Invoke this:\n\n   ```sh\n   printf 'hello\\n'\n   ```\n\n"
            "   Expect exit code `0` with this stdout:\n\n   > ```text\n   > hello\n   > ```")
            for number in range(58))
        path = self.write_guide('guide-install.md', body)
        baseline = path.read_text()
        self.index['workflows'] = {'guide-install.md': {
            'kind': 'retained', 'environment': self.environment,
            'baseline_revision': qualification.RETAINED_BASELINE,
            'source_record': qualification.RETAINED_RECORD}}
        self.save()
        with patch.object(qualification, 'baseline_source', return_value=baseline):
            result = self.check()['workflows']['guide-install.md']
            self.assertEqual(58, result['turns'])
            self.assertEqual('retained', result['kind'])
            path.write_text(qualification.retained_labels(baseline))
            self.assertEqual(result['payload_sha256'], self.check()['workflows']['guide-install.md']['payload_sha256'])
            revised = qualification.retained_labels(baseline)
            for old, new in [('Observed exit code `0`', 'Observed exit code `1`'),
                             ('> hello', '> altered')]:
                with self.subTest(revised_change=new):
                    path.write_text(revised.replace(old, new, 1))
                    with self.assertRaisesRegex(ValueError, 'retained commands, expectations or quotations changed'):
                        self.check()
            path.write_text(baseline)
            for old, new in [("printf 'hello\\n'", "printf 'changed\\n'"),
                             ('Expect exit code `0`', 'Expect exit code `1`'),
                             ('> hello', '> changed')]:
                with self.subTest(change=new):
                    path.write_text(baseline.replace(old, new, 1))
                    with self.assertRaisesRegex(ValueError, 'retained commands, expectations or quotations changed'):
                        self.check()
            path.write_text(baseline)
            self.index['workflows']['guide-install.md']['source_record'] += '/different'
            self.save()
            with self.assertRaisesRegex(ValueError, 'reviewed baseline and original recording'):
                self.check()


if __name__ == '__main__':
    unittest.main(verbosity=2)
