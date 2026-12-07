"""Real Git/signature qualification, independent origins, immutable prepared artifacts."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'tests/support'))
import documentation_reference as reference
from guavajam_test_support.discovery_fixture import Publisher
from workspace import ARCHIVER_NAME


class ArtifactDocumentationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix='artifact-documentation-')
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.root = Path(cls.temporary.name)
        cls.software = cls.root / 'software'
        cls.software.mkdir()
        paths = subprocess.check_output(['git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z'], cwd=ROOT)
        for raw in set(filter(None, paths.split(b'\0'))):
            path = Path(os.fsdecode(raw))
            if (ROOT / path).is_file():
                (cls.software / path).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / path, cls.software / path)
        cls.env = {**os.environ, 'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_SYSTEM': os.devnull,
                   'GIT_TERMINAL_PROMPT': '0'}
        cls.git('init', '-q', '-b', 'main')
        cls.git('config', 'user.name', 'Synthetic Software Reviewer')
        cls.git('config', 'user.email', 'reviewer@example.test')
        cls.git('add', '.')
        cls.git('-c', 'commit.gpgsign=false', 'commit', '-qm', 'Trusted native software origin')
        cls.origin = cls.git('rev-parse', 'HEAD')
        generated = cls.root / 'generated'
        cls.command([sys.executable, 'tools/documentation_reference.py', 'generate',
                     '--source-revision', cls.origin, '--output', str(generated)])
        cls.publisher = Publisher(cls.root / 'publication')
        shutil.rmtree(cls.publisher.repo / 'content')
        shutil.copytree(generated / 'content', cls.publisher.repo / 'content')
        facts = {'schema': 'guavajam.work.v1', 'title': 'Artifact qualification documentation',
                 'author': 'Example Author', 'language': 'en', 'rights': 'Apache-2.0'}
        links = '[Verify the source contract](reference-source-contract.md#metadata).'
        guide = ('---\ntitle: Follow the software\nmetadata:\n  type: workflow\n'
                 '  component: guavajam\n  basis: authored\n---\n\n'
                 '<a id="metadata"></a>\n\n<a id="references"></a>\n\n' + links + '\n')
        (cls.publisher.repo / 'content/supporting/guide.md').write_text(guide)
        cls.manuscript = ('---\n' + yaml.safe_dump(facts, sort_keys=False) + '---\n\n'
                          '<a id="commands"></a>\n## Tasks and commands\n\n'
                          '[Follow the software](supporting/guide.md#references).\n')
        (cls.publisher.repo / 'content/manuscript.md').write_text(cls.manuscript)
        # Neither executable content nor repository configuration may choose tools.
        cls.marker = cls.root / 'candidate-executed'
        (cls.publisher.repo / 'content/evil.py').write_text('from pathlib import Path\nPath(' + repr(str(cls.marker)) + ').touch()\n')
        (cls.publisher.repo / 'mise.toml').write_text('[hooks]\nenter = "touch ' + str(cls.marker) + '"\n')
        cls.publisher.git('add', 'mise.toml')
        cls.edition = cls.publisher.publish('Publish complete documentation')
        (cls.software / 'README.md').write_text((cls.software / 'README.md').read_text() + '\nA later editorial software revision.\n')
        cls.git('add', 'README.md')
        cls.git('-c', 'commit.gpgsign=false', 'commit', '-qm', 'Later software with unchanged core scope')
        cls.selected = cls.git('rev-parse', 'HEAD')
        cls.prior_edition = cls.edition
        current = cls.root / 'current-generated'
        cls.command([sys.executable, 'tools/documentation_reference.py', 'generate',
                     '--source-revision', cls.selected, '--output', str(current)])
        shutil.copytree(current / 'content', cls.publisher.repo / 'content', dirs_exist_ok=True)
        cls.edition = cls.publisher.publish('Publish fresh exact-source documentation')
        cls.software_refs = cls.git('for-each-ref', '--format=%(refname) %(objectname)')

    @classmethod
    def command(cls, args, *, check=True):
        result = subprocess.run(args, cwd=cls.software, env=cls.env, text=True, capture_output=True)
        if check and result.returncode:
            raise AssertionError('native fixture command failed: ' + Path(args[0]).name + '\n' + result.stderr[-5000:])
        return result

    @classmethod
    def git(cls, *args):
        return cls.command(['git', *args]).stdout.strip()

    def setUp(self):
        self.publisher.git('checkout', '-q', 'main')
        self.publisher.git('reset', '--hard', self.edition)
        self.publisher.git('clean', '-fd')

    def payload(self, **changes):
        values = {'software_revision': self.selected, 'repo': str(self.publisher.repo),
                  'edition': self.edition, 'allowed_signers': str(self.publisher.allowed_signers)}
        values.update(changes)
        return values

    def inspect(self, *, expect=None, **changes):
        code = ('import json,sys; sys.path.insert(0,"tools"); '
                'from documentation_qualification import inspect_documentation; '
                'print(json.dumps(inspect_documentation(**json.loads(sys.argv[1]))))')
        result = self.command([sys.executable, '-c', code, json.dumps(self.payload(**changes))], check=False)
        if expect:
            self.assertNotEqual(0, result.returncode)
            self.assertIn(expect, result.stderr)
            return
        self.assertEqual(0, result.returncode, result.stderr)
        return json.loads(result.stdout)

    def prepare(self, output, *, package='guavajam', docs=True, check=True):
        version = tomllib.loads((self.software / 'pyproject.toml').read_text())['project']['version']
        args = [sys.executable, 'tools/prepare_artifacts.py', '--package', package, '--version', version,
                '--software-revision', self.selected, '--output', str(output),
                '--documentation-repo', str(self.publisher.repo)]
        if docs:
            args += ['--documentation-edition', self.edition,
                     '--documentation-allowed-signers', str(self.publisher.allowed_signers)]
        return self.command(args, check=check)

    def test_exact_clean_software_and_external_publisher_policy_are_required(self):
        self.inspect(software_revision=self.origin, expect='exact clean checkout')
        policy = self.publisher.repo / 'untrusted-policy'
        policy.write_bytes(self.publisher.allowed_signers.read_bytes())
        self.inspect(allowed_signers=str(policy), expect='external operator policy')
        (self.software / 'README.md').write_text('Dirty selected source.\n')
        try:
            self.inspect(expect='clean software source required')
        finally:
            self.git('restore', 'README.md')

    def test_an_accepted_older_edition_cannot_qualify_later_software_with_unchanged_native_facts(self):
        self.inspect(edition=self.prior_edition, expect='exact selected software revision and tree')

    def test_even_an_identical_tree_requires_fresh_exact_commit_documentation(self):
        tree = self.git('rev-parse', 'HEAD^{tree}')
        self.git('-c', 'commit.gpgsign=false', 'commit', '--allow-empty', '-qm', 'Another candidate')
        try:
            current = self.git('rev-parse', 'HEAD')
            self.assertNotEqual(self.selected, current)
            self.assertEqual(tree, self.git('rev-parse', 'HEAD^{tree}'))
            self.inspect(software_revision=current, expect='exact selected software revision and tree')
        finally:
            self.git('reset', '--hard', self.selected)

    def test_valid_signed_draft_is_not_an_accepted_edition(self):
        self.publisher.git('checkout', '-qb', 'unpublished-draft')
        (self.publisher.repo / 'content/manuscript.md').write_text(self.manuscript + '\nDraft correction.\n')
        draft = self.publisher.publish('Valid signed draft outside accepted history')
        self.inspect(edition=draft, expect='not an accepted edition')

    def test_external_publisher_identity_and_content_changing_edition_are_required(self):
        stranger = Publisher(self.root / 'unrelated-publisher')
        self.inspect(allowed_signers=str(stranger.allowed_signers), expect='signature')
        (self.publisher.repo / 'README.md').write_text('Administrative-only change.\n')
        self.publisher.git('add', 'README.md')
        self.publisher.git('-c', 'commit.gpgsign=false', 'commit', '-qm', 'No new documentation edition')
        self.inspect(edition=self.publisher.git('rev-parse', 'HEAD'), expect='not an accepted edition')

    def test_invalid_accepted_history_fails_closed(self):
        (self.publisher.repo / 'content/manuscript.md').write_text(self.manuscript + '\nUnsigned correction.\n')
        self.publisher.git('add', 'content')
        self.publisher.git('-c', 'commit.gpgsign=false', 'commit', '-qm', 'Invalid unsigned accepted content')
        self.inspect(expect='signed commit')

    def test_complete_owned_set_stale_facts_and_forged_provenance_are_rejected(self):
        for case in ['missing', 'extra', 'altered', 'stale', 'origin', 'origin-tree']:
            with self.subTest(case=case):
                self.publisher.git('reset', '--hard', self.edition)
                self.publisher.git('clean', '-fd')
                root = self.publisher.repo
                manifest_path = root / reference.MANIFEST
                data = json.loads(manifest_path.read_bytes())
                if case == 'missing':
                    (root / 'content/supporting/reference-source-contract.md').unlink()
                elif case == 'extra':
                    (root / 'content/supporting/reference-extra.md').write_text('---\ntitle: Unexpected\n---\n\n<a id="extra"></a>\n\nUnexpected generated document.\n')
                elif case == 'altered':
                    with (root / 'content/supporting/reference-source-contract.md').open('a') as stream:
                        stream.write('\n<a id="altered"></a>\n\nAltered generated text.\n')
                elif case == 'stale':
                    data['facts']['source']['publication_ref'] = 'refs/heads/wrong'
                    manifest_path.write_bytes(reference.encoded(data))
                elif case == 'origin-tree':
                    data['origin']['tree'] = '0' * 40
                    manifest_path.write_bytes(reference.encoded(data))
                else:
                    data['origin']['revision'] = self.edition
                    manifest_path.write_bytes(reference.encoded(data))
                candidate = self.publisher.publish('Signed candidate with ' + case + ' reference evidence')
                expected = {'missing': 'broken local link', 'extra': 'generated reference output',
                            'altered': 'altered generated reference', 'stale': 'stale native reference facts',
                            'origin': 'exact selected software revision and tree',
                            'origin-tree': 'exact selected software revision and tree'}[case]
                self.inspect(edition=candidate, expect=expected)

    def test_prepared_artifacts_bind_real_hashes_exact_origin_and_inert_source(self):
        output = self.root / 'prepared-core'
        self.prepare(output)
        original = (output / 'EVIDENCE.json').read_bytes()
        evidence = json.loads(original)
        self.assertEqual('guavajam.prepared-artifacts.v1', evidence['schema'])
        self.assertEqual(self.selected, evidence['software']['revision'])
        documentation = evidence['documentation']
        self.assertEqual(self.edition, documentation['edition'])
        self.assertEqual(self.selected, documentation['origin']['revision'])
        self.assertEqual({'kind': 'clean-git', 'revision': self.selected,
                          'tree': self.git('rev-parse', 'HEAD^{tree}')}, documentation['software'])
        self.assertEqual({'guavajam', 'documentation-reference'}, {c['name'] for c in documentation['native_behavior']})
        self.assertEqual(len(reference.generated_files(reference.native_facts())), len(documentation['generated_files']))
        self.assertEqual(2, len(evidence['artifacts']))
        for name, record in evidence['artifacts'].items():
            self.assertEqual(hashlib.sha256((output / name).read_bytes()).hexdigest(), record['sha256'])
        for row in (output / 'SHA256SUMS').read_text().splitlines():
            digest, name = row.split('  ')
            self.assertEqual(hashlib.sha256((output / name).read_bytes()).hexdigest(), digest)
        self.assertFalse(self.marker.exists())
        self.assertEqual(self.software_refs, self.git('for-each-ref', '--format=%(refname) %(objectname)'))
        self.assertFalse(self.git('status', '--porcelain'))
        self.assertNotEqual(0, self.prepare(output, check=False).returncode)
        self.assertEqual(original, (output / 'EVIDENCE.json').read_bytes())
        # A later editorial documentation edition needs neither new software nor a release.
        (self.publisher.repo / 'content/manuscript.md').write_text(self.manuscript + '\nEditorial clarification.\n')
        corrected = self.publisher.publish('Independent documentation correction')
        later = self.inspect(edition=corrected)
        self.assertEqual(self.selected, later['origin']['revision'])
        self.assertEqual(corrected, later['edition'])
        self.assertEqual(original, (output / 'EVIDENCE.json').read_bytes())
        self.assertNotIn(str(self.root), original.decode())

    def test_archiver_remains_independent_and_output_custody_is_enforced(self):
        output = self.root / 'prepared-archiver'
        self.assertNotEqual(0, self.prepare(output, package=ARCHIVER_NAME, docs=False, check=False).returncode)
        self.assertFalse(output.exists())
        self.prepare(output, package=ARCHIVER_NAME)
        evidence = json.loads((output / 'EVIDENCE.json').read_bytes())
        self.assertEqual(self.edition, evidence['documentation']['edition'])
        self.assertIn(ARCHIVER_NAME, evidence['documentation']['components'])
        self.assertEqual([ARCHIVER_NAME], evidence['packages'])
        self.assertEqual(1, len(evidence['artifacts']))
        self.assertNotEqual(0, self.prepare(self.software / 'inside-source', docs=False, check=False).returncode)
        alias = self.root / 'alias'
        alias.symlink_to(self.root, target_is_directory=True)
        self.assertNotEqual(0, self.prepare(alias / 'unsafe', check=False).returncode)

    def test_documentation_requires_an_independent_git_repository(self):
        self.inspect(repo=str(self.software), expect='separate standalone work repository')
        worktree = self.root / 'software-worktree'
        self.git('worktree', 'add', '--detach', str(worktree), self.selected)
        try:
            self.inspect(repo=str(worktree), expect='separate standalone work repository')
        finally:
            self.git('worktree', 'remove', '--force', str(worktree))

    def test_workflow_selects_trusted_software_and_external_publisher_policy(self):
        # GitHub dispatch and trust choices are part of the artifact authority boundary.
        workflow = yaml.safe_load((ROOT / '.github/workflows/prepare-release.yml').read_text())
        self.assertEqual({'contents': 'read'}, workflow['permissions'])
        dispatch = workflow.get('on', workflow.get(True))['workflow_dispatch']
        self.assertIs(True, dispatch['inputs']['documentation_edition']['required'])
        job = workflow['jobs']['prepare']
        self.assertEqual("github.ref == 'refs/heads/main'", job['if'])
        checkout = next(s for s in job['steps'] if s.get('uses', '').startswith('actions/checkout@'))
        self.assertEqual('${{ inputs.software_revision }}', checkout['with']['ref'])
        self.assertEqual(0, checkout['with']['fetch-depth'])
        self.assertIs(False, checkout['with']['persist-credentials'])
        runs = '\n'.join(s.get('run', '') for s in job['steps'])
        self.assertIn('merge-base --is-ancestor', runs)
        docs = [s for s in job['steps'] if s.get('uses', '').startswith('actions/checkout@')][1]
        self.assertEqual('${{ inputs.documentation_repository }}', docs['with']['repository'])
        self.assertEqual('refs/heads/main', docs['with']['ref'])
        self.assertEqual(0, docs['with']['fetch-depth'])
        self.assertIs(False, docs['with']['persist-credentials'])
        self.assertIs(True, dispatch['inputs']['documentation_repository']['required'])
        self.assertIn('--documentation-repo "$RUNNER_TEMP/documentation-source"', runs)
        self.assertIn('"$RUNNER_TEMP/prepared"', runs)
        self.assertTrue(any(s.get('env', {}).get('ALLOWED_SIGNERS') ==
                            '${{ vars.GUAVAJAM_DOCUMENTATION_ALLOWED_SIGNERS }}' for s in job['steps']))


if __name__ == '__main__':
    unittest.main(verbosity=2)
