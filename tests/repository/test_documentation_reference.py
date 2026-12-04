"""Native reference custody, source provenance and complete ordinary-work composition."""
from pathlib import Path
import importlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import documentation_reference as reference
from guavajam.validate_sources import validate_repository


class DocumentationReferenceTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def generate(self):
        target = self.root / 'generated'
        reference.generate(target, working_copy=True)
        return target

    def test_all_dispatcher_commands_have_runtime_parser_and_no_help_side_effects(self):
        for command, module in reference.COMMANDS.items():
            with self.subTest(command=command):
                parser = importlib.import_module('guavajam.' + module).argument_parser(prog='guavajam ' + command)
                with patch('subprocess.run', side_effect=AssertionError('parser must not run programs')):
                    self.assertIn('usage:', parser.format_help())
                self.assertTrue(parser.epilog)
                entry = 'from guavajam.cli import main; raise SystemExit(main())'
                result = subprocess.run([sys.executable, '-c', entry, command, '--help'],
                                        cwd=self.root, capture_output=True, text=True)
                self.assertEqual(0, result.returncode, result.stderr)
                self.assertIn('usage:', result.stdout)

    def test_generated_set_validates_as_an_ordinary_apache_documentation_work(self):
        target = self.generate()
        facts = {'schema': 'guavajam.work.v1', 'title': 'Synthetic core documentation',
                 'author': 'Example Author', 'language': 'en', 'rights': 'Apache-2.0'}
        generated = sorted((target / 'content/supporting').glob('reference-*.md'))
        links = '\n'.join('- [Reference](' + p.name + ')' for p in generated)
        guide = target / 'content/supporting/guide.md'
        guide.write_text('---\ntitle: Native references\nmetadata:\n  type: workflow\n  component: guavajam\n  basis: authored\n---\n\n<a name="metadata"></a>\n\n<a name="references"></a>\n\n' + links + '\n')
        manuscript = '---\n' + yaml.safe_dump(facts, sort_keys=False) + '---\n\n<a id="commands"></a>\n## Native command references\n\n' + '[Guide](supporting/guide.md#references)\n'
        (target / 'content/manuscript.md').write_text(manuscript)
        paths = [p.relative_to(target) for p in (target / 'content').rglob('*') if p.is_file()]
        self.assertEqual([], validate_repository(target, paths, enforce_version=True))
        manifest = reference.check_work(target, require_clean_origin=False)
        self.assertEqual(set(reference.COMMANDS), set(manifest['facts']['commands']))
        self.assertEqual(len(generated), len(manifest['files']))
        self.assertEqual({'init','render','site','update','index','preview','preview-docker'},
                         set(manifest['facts']['optional']['generator']))
        self.assertEqual(4, len(manifest['facts']['distributions']))
        for path in generated:
            self.assertIn('type: specification', path.read_text())
            self.assertIn('basis: generated', path.read_text())
            self.assertNotIn('Native reference:', path.read_text())
            self.assertNotIn('Declared operational context', path.read_text())
            self.assertNotIn('Native-generated parser facts', path.read_text())
            if path.name != 'reference-distributions.md':
                self.assertIn('version:', path.read_text())
            self.assertNotIn('Topic:', path.read_text())
            self.assertNotIn('==SUPPRESS==', path.read_text())
        self.assertEqual('working-copy', manifest['origin']['kind'])
        guide.write_text(guide.read_text().replace('basis: authored', 'basis: generated'))
        with self.assertRaisesRegex(ValueError, 'incorrect documentation basis'):
            reference.check_work(target, require_clean_origin=False)
        guide.write_text(guide.read_text().replace('basis: generated', 'basis: authored'))
        guide.write_text(guide.read_text().replace(links.splitlines()[0], '- An unlinked reference.'))
        with self.assertRaisesRegex(ValueError, 'specifications unreachable from workflows'):
            reference.check_work(target, require_clean_origin=False)
        with self.assertRaisesRegex(ValueError, 'clean software provenance'):
            reference.check_generated(target)

    def test_historical_vocabulary_requires_independent_origin_and_cannot_mix(self):
        target = self.generate()
        manifest_path = target / reference.MANIFEST
        manifest = json.loads(manifest_path.read_bytes())
        legacy = reference.generated_files(manifest['facts'], document_type='contract element')
        import hashlib
        for name, raw in legacy.items():
            (target / name).write_bytes(raw)
        manifest['files'] = {name: hashlib.sha256(raw).hexdigest() for name, raw in legacy.items()}
        manifest['origin'] = {'kind': 'clean-git', 'revision': '1' * 40, 'tree': '2' * 40,
                              'tools': manifest['origin']['tools']}
        manifest_path.write_bytes(reference.encoded(manifest))
        links = '\n'.join('- [Reference](' + Path(name).name + ')' for name in legacy)
        guide = target / 'content/supporting/guide.md'
        guide.write_text(reference.document_frontmatter('History', metadata=[
            ('type', 'guided workflow'), ('component', 'guavajam'), ('basis', 'authored')])
            + reference.block('metadata', '') + reference.block('references', links))
        facts = {'schema': 'guavajam.work.v1', 'title': 'Historical example',
                 'author': 'Example Author', 'language': 'en', 'rights': 'Apache-2.0'}
        (target / 'content/manuscript.md').write_text('---\n' + yaml.safe_dump(facts, sort_keys=False)
            + '---\n\n[History](supporting/guide.md)\n')
        with self.assertRaisesRegex(ValueError, 'stale native reference facts'):
            reference.check_generated(target)
        verified = []
        reference.check_work(target, verify_origin=lambda value: verified.append(value))
        self.assertEqual([manifest], verified)
        guide.write_text(guide.read_text().replace('type: guided workflow', 'type: workflow'))
        with self.assertRaisesRegex(ValueError, 'incorrect documentation type'):
            reference.check_work(target, verify_origin=lambda value: None)

    def test_complete_owned_set_rejects_missing_unexpected_modified_and_stale_output(self):
        target = self.generate()
        path = target / 'content/supporting/reference-command-init.md'
        original = path.read_bytes()
        for kind in ['missing', 'unexpected', 'altered', 'stale', 'manifest-format']:
            with self.subTest(kind=kind):
                manifest = target / reference.MANIFEST
                saved_manifest = manifest.read_bytes()
                extra = target / 'content/supporting/reference-extra.bin'
                if kind == 'missing':path.unlink()
                elif kind == 'unexpected':extra.write_bytes(b'not owned')
                elif kind == 'altered':path.write_bytes(original + b'Extra text\n')
                elif kind == 'manifest-format':manifest.write_bytes(saved_manifest + b'\n')
                else:
                    data = json.loads(saved_manifest);data['facts']['source']['publication_ref'] = 'refs/heads/wrong'
                    manifest.write_bytes(reference.encoded(data))
                with self.assertRaises(ValueError):reference.check_generated(target, require_clean_origin=False)
                path.write_bytes(original);extra.unlink(missing_ok=True);manifest.write_bytes(saved_manifest)
        self.assertTrue(reference.check_generated(target, require_clean_origin=False))

    def test_candidate_programs_stay_inert_and_symlinks_cannot_escape_the_owned_set(self):
        target = self.generate()
        marker = self.root / 'executed'
        (target / 'run.py').write_text('raise AssertionError("candidate must stay inert")\n')
        (target / 'mise.toml').write_text('[hooks]\nenter = "touch ' + str(marker) + '"\n')
        reference.check_generated(target, require_clean_origin=False)
        self.assertFalse(marker.exists())
        path = target / 'content/supporting/reference-command-init.md'
        saved = path.read_bytes();path.unlink();outside = self.root / 'outside';outside.write_bytes(saved);path.symlink_to(outside)
        with self.assertRaises(ValueError):reference.check_generated(target, require_clean_origin=False)

    def test_reference_origin_cannot_claim_different_source_or_tool_evidence(self):
        target = self.generate()
        path = target / reference.MANIFEST
        original = path.read_bytes()
        for key, value in [('worktree_sha256', '0' * 64), ('tools', {'python': '0.0.0', 'uv': '0.0.0', 'pandoc': '0.0.0'})]:
            with self.subTest(field=key):
                data = json.loads(original);data['origin'][key] = value;path.write_bytes(reference.encoded(data))
                with self.assertRaises(ValueError):reference.check_generated(target, require_clean_origin=False)
        path.write_bytes(original)

    def test_native_facts_ignore_runtime_environment_and_preserve_component_ownership(self):
        before = reference.native_facts()
        with patch.dict(os.environ, {'GUAVAJAM_BASE_SHA': 'f' * 40, 'GH_TOKEN': 'synthetic-never-emit'}):
            self.assertEqual(before, reference.native_facts())
        self.assertNotIn('synthetic-never-emit', json.dumps(before))
        self.assertEqual('guavajam', before['package']['name'])
        self.assertEqual({'guavajam'}, set(before['package']['entry_points']))
        self.assertEqual('guavajam.public-surface.v1', before['scope'])

    def test_first_work_cells_must_match_trusted_fixture(self):
        from guavajam.supporting_metadata import document_frontmatter
        path = self.root / 'content/supporting/guide-compose.md'
        path.parent.mkdir(parents=True)
        body = ''.join(reference.block('cell-' + str(i), '```bash\n' + cell + '\n```')
                       for i, cell in enumerate(reference.first_work_cells()))
        source = document_frontmatter('Synthetic cells') + body.rstrip() + '\n'
        path.write_text(source)
        reference.check_first_work(self.root)
        path.write_text(source.replace('umask 077', 'umask 022', 1))
        with self.assertRaisesRegex(ValueError, 'command cells differ'):
            reference.check_first_work(self.root)

    def test_first_publication_journey(self):
        env = {**os.environ, 'TMPDIR': str(self.root),
               'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_SYSTEM': os.devnull,
               'CODE': reference.run('git', 'rev-parse', 'HEAD'),
               'PATH': str(Path(sys.executable).parent) + os.pathsep + os.environ['PATH']}
        # Apply fail-fast and the expected failure in the test, not in the lesson.
        # Keep one shell so the original command cells share their local state.
        source = (ROOT / 'tests/repository/first_work.sh').read_text('utf-8')
        before, tail = source.split('# cell rollback\n', 1)
        rollback, after = tail.split('# cell unchanged\n', 1)
        driver = (before + 'if\n' + rollback +
                  'then\n  echo "Unexpected acceptance of an earlier history" >&2\n'
                  '  exit 1\nelse\n  test "$?" -eq 1\nfi\n' + after)
        result = subprocess.run(['bash', '-eu', '-o', 'pipefail', '-c', driver],
                                cwd=self.root, env=env, capture_output=True, text=True, timeout=180)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertIn('accepted revision must remain on the first-parent history', result.stderr)
        [catalog_path] = self.root.glob('*/accepted.json')
        lab = catalog_path.parent
        revisions = reference.run('git', 'rev-list', '--first-parent', '--reverse',
                                  'refs/heads/guavajam', cwd=lab / 'field-notes').splitlines()
        self.assertEqual(2, len(revisions))
        catalog = json.loads(catalog_path.read_bytes())
        self.assertEqual(revisions, [item['revision'] for item in catalog['editions']])
        self.assertEqual(revisions[-1], catalog['tip'])
        self.assertEqual(catalog_path.read_bytes(), (lab / 'retained-copy.json').read_bytes())
        citation = json.loads((lab / 'citation.json').read_bytes())
        self.assertEqual(revisions[0], citation['citation']['revision'])
        self.assertEqual('observation', citation['citation']['anchor'])
        self.assertIs(False, citation['assets_verified'])

    def test_clean_source_identity_requires_exact_native_git_state(self):
        repo = self.root / 'software';repo.mkdir()
        def git(*args):
            return subprocess.check_output(['git', *args], cwd=repo, stderr=subprocess.PIPE, text=True).strip()
        git('init', '-q', '-b', 'main');git('config', 'user.name', 'Example');git('config', 'user.email', 'example@example.test')
        (repo / 'code.py').write_text('print("original")\n');git('add', '.');git('-c', 'commit.gpgsign=false', 'commit', '-qm', 'Initial source')
        identity = reference.source_identity(repo)
        self.assertEqual(git('rev-parse', 'HEAD'), identity['revision'])
        (repo / 'code.py').write_text('print("dirty")\n')
        with self.assertRaisesRegex(ValueError, 'clean software source required'):reference.source_identity(repo)
        preview = reference.source_identity(repo, working_copy=True)
        self.assertIsNone(preview['revision']);self.assertEqual(identity['revision'], preview['base_revision'])
        (repo / 'untracked.py').write_text('print("new")\n')
        self.assertNotEqual(preview['worktree_sha256'], reference.source_identity(repo, working_copy=True)['worktree_sha256'])


class DocumentationReadingTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (self.root / 'content/supporting').mkdir(parents=True)
        self.manuscript = Path('content/manuscript.md')
        self.write_manuscript('[Install](supporting/install.md). [Read](supporting/read.md).')
        self.write_document('install', 'workflow', '[Read](read.md).')
        self.write_document('read', 'workflow', '[Publication](publication.md).')
        self.write_document('publication', 'specification', '[Arguments](arguments.md).')
        self.write_document('arguments', 'specification', '[Publication](publication.md).')

    def write_manuscript(self, body):
        fields = {'schema': 'guavajam.work.v1', 'title': 'Synthetic software work',
                  'author': 'Example Author', 'language': 'en', 'rights': 'Apache-2.0'}
        (self.root / self.manuscript).write_text(
            '---\n' + yaml.safe_dump(fields, sort_keys=False) + '---\n\n'
            '<a id="entry"></a>\n\n' + body + '\n')

    def write_document(self, name, kind, body, **changes):
        metadata = {'type': kind, 'component': 'guavajam', 'basis': 'authored', **changes}
        path = Path('content/supporting') / (name + '.md')
        (self.root / path).write_text(reference.document_frontmatter(name, metadata=metadata.items()) +
            '<a name="metadata"></a>\n\n' + reference.block('body', body).rstrip() + '\n')
        return path

    def check(self, generated=(), *, require_workflow_compatibility=False):
        paths = [self.manuscript, *(path.relative_to(self.root)
                                  for path in (self.root / 'content/supporting').glob('*.md'))]
        kinds = reference.check_document_metadata(self.root, paths, generated,
            require_workflow_compatibility=require_workflow_compatibility)
        reference.check_reading_graph(self.root, paths, kinds)

    def test_shared_workflows_and_deeper_contract_links_form_valid_reading_paths(self):
        self.check()
        self.write_document('read', 'workflow', '[Publication](publication.md#body). [Install](install.md).')
        self.check()

    def test_every_workflow_needs_a_manuscript_entry_even_when_another_workflow_links_it(self):
        self.write_manuscript('[Install](supporting/install.md).')
        with self.assertRaisesRegex(ValueError, 'workflows missing from manuscript: content/supporting/read.md'):
            self.check()

    def test_manuscript_links_and_disconnected_cycles_do_not_supply_workflow_context(self):
        self.write_document('read', 'workflow', '[Introduction](../manuscript.md#entry).')
        self.write_manuscript('[Install](supporting/install.md). [Read](supporting/read.md). '
                              '[Publication](supporting/publication.md).')
        with self.assertRaisesRegex(ValueError, 'specifications unreachable from workflows'):
            self.check()

    def test_lowercase_types_and_basis_are_a_scoped_convention_with_independent_meanings(self):
        path = self.root / 'content/supporting/publication.md'
        source = path.read_text()
        for old, new, diagnostic in [
            ('type: specification', 'Type: specification', 'labels must be lowercase'),
            ('type: specification', 'type: context research', 'incorrect documentation type'),
            ('type: specification', 'type: contract element', 'incorrect documentation type'),
            ('type: specification', 'type: Specification', 'incorrect documentation type'),
            ('  type: specification\n', '', 'incorrect documentation type'),
            ('basis: authored', 'basis: Authored', 'incorrect documentation basis'),
            ('basis: authored', 'basis: generated', 'incorrect documentation basis'),
            ('component: guavajam', 'component: unknown', 'incorrect documentation component'),
        ]:
            with self.subTest(new=new):
                path.write_text(source.replace(old, new))
                # The ordinary source parser still preserves any literal label/value.
                reference.split_frontmatter(path.read_text())
                with self.assertRaisesRegex(ValueError, diagnostic):
                    self.check()
        path.write_text(source)
        self.write_document('arguments', 'specification', 'Native arguments.', basis='generated')
        self.check(generated={'content/supporting/arguments.md'})
        self.write_document('arguments', 'workflow', 'Native arguments.', basis='generated')
        with self.assertRaisesRegex(ValueError, 'generated documentation must be a specification'):
            self.check(generated={'content/supporting/arguments.md'})

    def test_contract_only_inventory_cannot_stand_in_for_guided_workflows(self):
        self.write_document('install', 'specification', '[Read](read.md).')
        self.write_document('read', 'specification', '[Publication](publication.md).')
        with self.assertRaisesRegex(ValueError, 'documentation needs a workflow'):
            self.check()

    def test_current_workflows_declare_one_case_without_changing_historical_or_contract_metadata(self):
        # Existing accepted editions remain inspectable under their original convention.
        self.check()
        with self.assertRaisesRegex(ValueError, 'workflow compatibility requires one lowercase os'):
            self.check(require_workflow_compatibility=True)
        environment = {'os': 'ubuntu 24.04', 'architecture': 'x86-64', 'shell': 'bash'}
        self.write_document('install', 'workflow', '[Read](read.md).', **environment)
        self.write_document('read', 'workflow', '[Publication](publication.md).',
                            **environment, host='ubuntu 24.04', browser='firefox 157', storage='seaweedfs 4.53')
        self.check(require_workflow_compatibility=True)
        # A contract may describe requirements; it does not claim an exercised workflow.
        self.write_document('arguments', 'specification', 'Native arguments.', os=['Linux', 'macOS'])
        self.check(require_workflow_compatibility=True)

    def test_workflow_conditions_reject_missing_plural_empty_or_divergent_claims(self):
        environment = {'os': 'ubuntu 24.04', 'architecture': 'x86-64', 'shell': 'bash'}
        self.write_document('read', 'workflow', '[Publication](publication.md).', **environment)
        for name in environment:
            for value in (None, '', ' ', ['ubuntu 24.04', 'debian 13'], 'Unreviewed', 'two\nlines'):
                with self.subTest(field=name, value=value):
                    fields = dict(environment)
                    if value is None:
                        del fields[name]
                    else:
                        fields[name] = value
                    path = self.write_document('install', 'workflow', '[Read](read.md).', **fields)
                    # Generic GuavaJam metadata still accepts and preserves literal values.
                    reference.split_frontmatter((self.root / path).read_text())
                    with self.assertRaisesRegex(ValueError, 'workflow compatibility requires one lowercase ' + name):
                        self.check(require_workflow_compatibility=True)
        for value in ('', 'Chrome 140', ['chrome 140', 'firefox 157']):
            with self.subTest(browser=value):
                self.write_document('install', 'workflow', '[Read](read.md).',
                                    **environment, browser=value)
                with self.assertRaisesRegex(ValueError, 'workflow compatibility requires one lowercase browser'):
                    self.check(require_workflow_compatibility=True)
        self.write_document('install', 'workflow', '[Read](read.md).',
                            **environment, storage=['seaweedfs 4.53', 'another provider'])
        with self.assertRaisesRegex(ValueError, 'workflow compatibility requires one lowercase storage'):
            self.check(require_workflow_compatibility=True)
        for value in ('', 'Ubuntu 24.04', ['ubuntu 24.04', 'debian 13']):
            with self.subTest(host=value):
                self.write_document('install', 'workflow', '[Read](read.md).',
                                    **environment, host=value)
                with self.assertRaisesRegex(ValueError, 'workflow compatibility requires one lowercase host'):
                    self.check(require_workflow_compatibility=True)
        self.write_document('install', 'workflow', '[Read](read.md).',
                            **environment, **{'observed on': 'debian 13'})
        with self.assertRaisesRegex(ValueError, 'compatibility and observations must use the same conditions'):
            self.check(require_workflow_compatibility=True)
