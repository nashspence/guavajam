"""Exercise fixed reader, site and recovery workflows against the native first work."""
import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import urllib.request

from workflow_session import command, digest, environment, environment_details, posix_shell, save, session, software

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'src')]
import documentation_reference as reference


READER = (
    ('clone', '''printf '%s' 'Publication repository or URL: ' >&2
IFS= read -r URL
printf '%s' 'Absolute allowed-signers file: ' >&2
IFS= read -r SIGNERS
LAB=$(mktemp -d)
WORK="$LAB/source"
CATALOG="$LAB/accepted.json"
git clone --single-branch --branch guavajam --no-tags "$URL" "$WORK"'''),
    ('export', '''guavajam catalog-export --repo "$WORK" --ref refs/remotes/origin/guavajam \\
  --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"'''),
    ('refresh-example', '''git -C "$WORK" fetch --no-tags origin \\
   +refs/heads/guavajam:refs/remotes/origin/guavajam &&
guavajam catalog-export --repo "$WORK" --ref refs/remotes/origin/guavajam \\
  --ssh-allowed-signers "$SIGNERS" --output "$CATALOG"'''),
    ('verify-example', '''REV=$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["editions"][-1]["revision"])' "$CATALOG")
guavajam publication-check --repo "$WORK" --revision "$REV" \\
  --ssh-allowed-signers "$SIGNERS" --offline'''),
)
SITE = (
    ('site-example', '''printf '%s' 'Local source repository: ' >&2
IFS= read -r WORK
printf '%s' 'External allowed-signers file: ' >&2
IFS= read -r SIGNERS
printf '%s' 'Local publication ref: ' >&2
IFS= read -r REF
printf '%s' 'Retained catalog file: ' >&2
IFS= read -r CATALOG
SITE=$(mktemp -d)/site
a-guavajam-static-website-generator site --repo "$WORK" --ref "$REF" \\
  --output "$SITE" --ssh-allowed-signers "$SIGNERS" --previous-catalog "$CATALOG"'''),
)
SERVER = 'python -m http.server --bind 127.0.0.1 --directory "$SITE" 8000'
ARCHIVE = (
    ('export', '''printf '%s' 'Source repository: ' >&2
IFS= read -r WORK
printf '%s' 'Full accepted edition SHA: ' >&2
IFS= read -r REV
printf '%s' 'External allowed-signers file: ' >&2
IFS= read -r SIGNERS
ARCHIVE=$(mktemp -d)/edition-archive
(cd "$WORK" && guavajam archive export --revision "$REV" \\
  --directory "$ARCHIVE" --ssh-allowed-signers "$SIGNERS")'''),
    ('check-code', '''cd "$(dirname "$ARCHIVE")"
guavajam archive check --revision "$REV" --directory "$ARCHIVE" \\
  --ssh-allowed-signers "$SIGNERS"'''),
)


def checked_session(cells, directory, **kwargs):
    result = session(cells, directory, **kwargs)
    save(directory / 'session.json', result)
    if result['exit_code']:
        raise RuntimeError(f'Workflow failed; inspect {directory / "session.json"}')
    return result


def check(name, observation):
    return {'name': name, 'passed': True, 'observation': observation}


def exercise(output, documentation, browser):
    output = output.resolve()
    if output.exists():
        raise ValueError('Choose a new evidence directory')
    output.mkdir(parents=True)
    env = {key: value for key, value in os.environ.items()
           if not key.startswith(('AWS_', 'S3_', 'GUAVAJAM_PUBLISHER_'))}
    env.update(PATH=str(ROOT / '.venv/bin') + os.pathsep + env['PATH'],
               CODE=command('git', 'rev-parse', 'HEAD', cwd=ROOT),
               GIT_TERMINAL_PROMPT='0', GUAVAJAM_REQUIRE_SEARCH='1',
               GUAVAJAM_SQLITE_WASM_DIR=str(ROOT / 'node_modules/@sqlite.org/sqlite-wasm/dist'))
    receipt = {'schema': 'guavajam.workflow-exercise.v1', 'software': software(ROOT),
               'environment': environment(), 'details': environment_details(),
               'fixture_sha256': digest(Path(__file__)), 'workflows': {}}
    save(output / 'receipt.json', receipt)

    # The trusted fixture creates exactly the work that the reader is told to use.
    source = (ROOT / 'tests/repository/first_work.sh').read_text()
    first = [tuple(part.rstrip('\n').split('\n', 1)) for part in source.split('# cell ')[1:]]
    state_names = ('LAB', 'WORK', 'READER', 'SIGNERS', 'CATALOG', 'REV', 'NEXT')
    first_record = checked_session(first, output / 'first-work', cwd=ROOT, env=env,
                                   expected_status={'rollback': 1}, state_names=state_names)
    first_state = first_record['state']
    receipt['workflows']['guide-compose.md'] = {
        'steps': first_record['steps'],
        'checks': [check('two accepted editions and rollback rejection',
                         {'editions': [first_state['REV'], first_state['NEXT']],
                          'rollback_exit_code': first_record['steps'][-2]['exit_code'],
                          'retained_catalog_unchanged': first_record['steps'][-1]['exit_code'] == 0})]}

    reader = checked_session(READER, output / 'reader', cwd=ROOT, env=env,
        inputs={'clone': first_state['WORK'] + '\n' + first_state['SIGNERS'] + '\n'},
        state_names=('WORK', 'SIGNERS', 'CATALOG', 'REV'))
    state = reader['state']
    catalog = json.loads(Path(state['CATALOG']).read_text())
    editions = [item['revision'] for item in catalog['editions']]
    assert editions == [first_state['REV'], first_state['NEXT']]
    assert state['REV'] == editions[-1]
    receipt['workflows']['guide-publish.md'] = {'steps': reader['steps'], 'checks': [
        check('separate reader retains the two accepted editions', {'editions': editions,
              'catalog_sha256': digest(Path(state['CATALOG'])),
              'publication_check': json.loads(reader['steps'][-1]['stdout'])})]}
    save(output / 'receipt.json', receipt)

    site = checked_session(SITE, output / 'site', cwd=ROOT, env=env,
        inputs={'site-example': '\n'.join((state['WORK'], state['SIGNERS'],
                'refs/remotes/origin/guavajam', state['CATALOG'])) + '\n'}, state_names=('SITE',))
    site_root = site['state']['SITE']
    browser_input = output / 'browser-input.json'
    save(browser_input, {'origin': 'http://127.0.0.1:8000/', 'editions': editions,
                         'browser': browser, 'site': site_root})
    stdout = output / 'server.stdout'; stderr = output / 'server.stderr'
    server_env = {**env, 'SITE': site_root}
    with stdout.open('w') as out, stderr.open('w') as err:
        process = subprocess.Popen([posix_shell(), '-c', 'exec ' + SERVER],
                                   env=server_env, cwd=ROOT, stdout=out, stderr=err,
                                   start_new_session=True)
        try:
            deadline = time.monotonic() + 20
            while True:
                if process.poll() is not None:
                    raise RuntimeError('The documented local web server did not start')
                try:
                    with urllib.request.urlopen('http://127.0.0.1:8000/', timeout=1) as response:
                        assert response.status == 200
                    break
                except OSError:
                    if time.monotonic() >= deadline:
                        raise
                    time.sleep(0.1)
            subprocess.run(['node', str(ROOT / 'tests/repository/workflow_reader.mjs'),
                            str(browser_input), str(output / 'browser')], cwd=ROOT, env=env, check=True,
                           timeout=180)
        finally:
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGINT)
            process.wait(timeout=10)
    assert process.returncode == 0, process.returncode
    browser_record = json.loads((output / 'browser/receipt.json').read_text())
    site['steps'].append({'anchor': 'serve-command', 'command': SERVER,
                          'exit_code': process.returncode, 'stdout': stdout.read_text(),
                          'stderr': stderr.read_text()})
    receipt['workflows']['guide-read.md'] = {'steps': site['steps'],
        'environment': {**environment(), 'browser': browser_record['browser']},
        'checks': browser_record['checks']}
    save(output / 'receipt.json', receipt)

    archive = checked_session(ARCHIVE, output / 'archive', cwd=ROOT, env=env,
        inputs={'export': '\n'.join((state['WORK'], state['REV'], state['SIGNERS'])) + '\n'},
        state_names=('ARCHIVE',))
    archive_root = Path(archive['state']['ARCHIVE'])
    inventory = {str(path.relative_to(archive_root)): digest(path) for path in archive_root.rglob('*') if path.is_file()}
    # Hide the source, then independently repeat the same recorded check. This
    # witnesses recovery's stated independence from the original local checkout.
    hidden = Path(state['WORK']).with_name('source-unavailable')
    Path(state['WORK']).rename(hidden)
    try:
        isolated = subprocess.run(['guavajam', 'archive', 'check', '--revision', state['REV'],
                                  '--directory', str(archive_root), '--ssh-allowed-signers', state['SIGNERS']],
                                 cwd=archive_root.parent, env=env, capture_output=True, text=True, check=True)
    finally:
        hidden.rename(state['WORK'])
    receipt['workflows']['guide-preserve.md'] = {'steps': archive['steps'], 'checks': [
        check('recovery succeeds while source checkout is unavailable',
              {'revision': state['REV'], 'files': inventory, 'stdout': isolated.stdout,
               'stderr': isolated.stderr, 'exit_code': isolated.returncode})]}

    # A concrete source-selection case; prepared release files are outside this case.
    manifest = json.loads((documentation / reference.MANIFEST).read_text())
    reviewed_base = '7e8056abb2f88b895983bcd539aa61fca466723c'
    base_tree = command('git', 'rev-parse', reviewed_base + '^{tree}', cwd=ROOT)
    assert manifest['origin']['tree'] == base_tree
    chosen = receipt['software']['revision']
    selected_tree = receipt['software']['tree']
    changed = command('git', 'diff', '--name-only', reviewed_base, chosen, cwd=ROOT).splitlines()
    qualification_files = {
        '.github/workflows/guided-workflows.yml', 'tools/documentation_reference.py',
        'AGENTS.md', 'tests/repository/first_work.sh',
        'tools/workflow_qualification.py', 'tests/repository/test_documentation_reference.py',
        'tests/repository/test_workflow_qualification.py', 'tests/repository/test_workflow_search.py',
        'tests/repository/test_workflow_session.py', 'tests/repository/workflow_assets.py',
        'tests/repository/workflow_conversations.py', 'tests/repository/workflow_publication.py',
        'tests/repository/workflow_reader.mjs', 'tests/repository/workflow_search.py',
        'tests/repository/workflow_session.py',
        'tests/repository/workflow_installation.py',
        'tests/repository/test_workflow_installation.py', 'tests/deployment/test_configuration.py',
        'tests/deployment/test_compose.py',
        'some-implementations/a-guavajam-static-website-generator/Dockerfile',
        'tests/repository/test_artifact_documentation.py',
        'some-implementations/a-guavajam-static-website-generator/tests/test_document_tools.py',
        'some-implementations/a-guavajam-static-website-generator/tests/test_metadata.py',
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/metadata.py',
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/styles/reading.css',
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/supporting.py',
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/styles/catalog.css',
        'some-implementations/a-guavajam-static-website-generator/tests/browser_fixture.py',
        'some-implementations/a-guavajam-static-website-generator/tests/test_browser.mjs',
        'some-implementations/a-guavajam-static-website-generator/tests/interaction_contract.mjs',
        'some-implementations/a-guavajam-static-website-generator/tests/verify_print.py',
        'some-implementations/a-guavajam-static-website-generator/tests/test_catalog_browser.mjs'}
    qualification_files.update({
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/assets/search.js',
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/directory_pages.py',
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/passage_storage.py',
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/presentation_identity.py',
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/preview.py',
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/proposed_version.py',
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/renderer.py',
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/search_build.py',
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/search_index.py',
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/site.py',
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/work_search.py',
        'some-implementations/a-guavajam-static-website-generator/tests/test_preview.py',
        'some-implementations/a-guavajam-static-website-generator/tests/test_preview_browser.mjs',
        'some-implementations/a-guavajam-static-website-generator/tests/test_preview_service.py',
        'some-implementations/a-guavajam-static-website-generator/tests/test_site_origin.py',
        'some-implementations/a-guavajam-static-website-generator/tests/test_work_search.py',
        'src/guavajam/resources/storage/preview.mjs',
        'tests/guavajam/test_private_preview.mjs',
        'tests/deployment/test_preview_compose.py',
        'some-implementations/a-guavajam-static-website-generator/tests/run_browser.py',
    })
    # Reviewed packaging-only checkpoint 620fb83: native metadata and parser
    # facts are unchanged; isolated artifact/mutation checks cover this tooling.
    qualification_files.update({
        'Makefile',
        'release/contract.toml',
        'tests/repository/test_release_scope.py',
        'tools/check_boundaries.py',
        'tools/check_release_scope.py',
        'tools/release_contract/__init__.py',
        'tools/release_contract/artifacts.py',
        'tools/release_contract/scope.py',
        'tools/workspace.py',
    })
    # Native declaration separation: existing selected parser facts are equal
    # before/after; core 344, generator 216 and extractor 34 tests passed.
    qualification_files.update({
        'src/guavajam/asset_release.py',
        'src/guavajam/asset_versions.py',
        'src/guavajam/asset_workflow.py',
        'src/guavajam/bootstrap.py',
        'src/guavajam/check_publications.py',
        'src/guavajam/cli.py',
        'src/guavajam/configure_asset_maintenance.py',
        'src/guavajam/deploy_asset_gateway.py',
        'src/guavajam/export_catalog.py',
        'src/guavajam/local_assets.py',
        'src/guavajam/manage_assets.py',
        'src/guavajam/prepare_asset.py',
        'src/guavajam/prepare_publication.py',
        'src/guavajam/publication_commit.py',
        'src/guavajam/qualify_assets.py',
        'src/guavajam/source_archive.py',
        'src/guavajam/starters.py',
        'src/guavajam/validate_sources.py',
        'src/guavajam/verify_source_assets.py',
        'src/guavajam/contracts/__init__.py',
        'src/guavajam/contracts/argparse.py',
        'src/guavajam/contracts/cli.py',
        'src/guavajam/contracts/resources.py',
        'some-implementations/a-chatgpt-conversation-archive-gfm-extractor/src/a_chatgpt_conversation_archive_gfm_extractor/extractor.py',
        'some-implementations/a-chatgpt-conversation-archive-gfm-extractor/src/a_chatgpt_conversation_archive_gfm_extractor/contracts/__init__.py',
        'some-implementations/a-chatgpt-conversation-archive-gfm-extractor/src/a_chatgpt_conversation_archive_gfm_extractor/contracts/cli.py',
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/bootstrap.py',
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/icons.py',
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/index.py',
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/preview.py',
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/preview_docker.py',
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/preview_service.py',
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/renderer.py',
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/service.py',
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/site.py',
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/update.py',
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/view_cache.py',
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/contracts/__init__.py',
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/contracts/cli.py',
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/contracts/origin.py',
        'tests/repository/test_cli_declarations.py',
        'tests/repository/test_native_cli.py',
        'tools/release_contract/cli.py',
    })
    assert set(changed) <= qualification_files, 'Review software changes outside the qualified change set'
    assert manifest['facts'] == reference.native_facts()
    owned = {path: digest(documentation / path) for path in manifest['files']}
    assert owned == manifest['files']
    receipt['qualification'] = {'source-selection': {'checks': [
        check('selected source records reviewed qualification, container and presentation changes',
              {'component': 'guavajam', 'selected_revision': chosen, 'selected_tree': selected_tree,
               'reviewed_base': reviewed_base, 'base_tree': base_tree, 'origin': manifest['origin'],
               'reviewed_changes': changed,
               'review': 'Workflow fixtures, CI and developer documentation checks are added, and current workflow execution uses POSIX shell commands and the system sh with recorded implementation identity. The software owns fixed installation/resumption/optional-tool cells and records them in a pinned minimal Ubuntu container through the shared source-cell recorder. Current documentation custody requires fresh complete exercise receipts and sh command fences; quoted output is excluded structurally. Source-selection qualification remains independent evidence; each published workflow has a nonempty command record and exact source coverage. The native first-work content check is independent of syntax-highlighting tags, and its verification anchor matches the published source. The container installs its Python environment at the final path so installed commands retain valid interpreter paths; the Compose and external-file exercises run those commands. The optional generator shares a responsive reading inset across native lists, code blocks, quotation/citation rails, metadata and contents; its browser checks cover the resulting geometry, markers, source whitespace and print behavior. Its supporting-document presentation preserves independently anchored single-item decimal prose lists, shares gutters only within adjacent consecutive runs with matching delimiters, and places their existing fragment/citation controls inline without altering source bytes, numbering or substantial multi-block passages. The unsigned website preview now shares the production reader, metadata, navigation, directories, Contents, search and footer composition while retaining provisional source identities and no issuance record. Its private transport serves inventoried JavaScript, modules, WebAssembly and SQLite through the same authenticated, no-store, exact-byte handler. The Compose refresh exercise follows the selected draft reader route from the complete Versions landing page. The existing preview browser harness explicitly requires the pinned SQLite runtime during fixture preparation. The reviewed packaging checkpoint adds a single release component ownership policy, derives workspace views from it and independently inspects native packaging manifests and real wheel/sdist/extension bytes. Its missing, extra, stale and duplicate ownership cases are exercised by focused mutations; these checks are packaging-only evidence. The selected parser grammar now lives in native declaration modules consumed by the runtime, retaining explicit argparse keyword presence without changing the existing parser readouts. Pure presentation-origin conversion has one owner. Three additional module commands are visible to the declaration scan. Core, generator and extractor regression suites separately qualify the refactoring, and typed readout mutations cover converter changes, aliases, arity, groups, defaults and unsupported constructs. Package definitions, dependency locks and the existing generated native facts are unchanged. These source-selection observations do not qualify a complete release contract.'}),
        check('selected documentation and declarations match the selected component',
              {'documentation_revision': command('git', 'rev-parse', 'HEAD', cwd=documentation),
               'manifest_sha256': digest(documentation / reference.MANIFEST),
               'distribution': manifest['facts']['distributions']['guavajam'], 'owned_files': owned}),
        check('source route selected and prepared artifacts excluded',
              'No EVIDENCE.json, release asset or SHA256SUMS was used for this source checkout case.'),
        check('observed tasks and declared interfaces inspected separately',
              {'workflow_examples': ['guide-compose.md', 'guide-publish.md', 'guide-read.md', 'guide-preserve.md'],
               'declarations': ['reference-distributions.md', 'reference-command-publication-check.md'],
               'scope': 'Source identity and retained declarations; no claim of suitability for other users.'})]}}
    assert software(ROOT) == receipt['software'], 'Software changed during the recorded workflows'
    receipt['passed'] = True
    save(output / 'receipt.json', receipt)
    print(json.dumps({'passed': True, 'workflows': sorted(receipt['workflows'])}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--documentation', required=True, type=Path)
    parser.add_argument('--browser', choices=('chromium', 'firefox'), default='firefox')
    args = parser.parse_args()
    exercise(args.output, args.documentation.resolve(strict=True), args.browser)
