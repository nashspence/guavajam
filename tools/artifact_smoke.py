"""Run outside the checkout with only the selected built distributions installed."""
from pathlib import Path
import importlib.util
import json
import os
import subprocess
import sys


def run(*args, cwd=None):
    return subprocess.check_output(args, cwd=cwd, text=True, stderr=subprocess.PIPE).strip()


def catalog_contract():
    from importlib.resources import files
    from guavajam import catalog
    from guavajam.contracts.catalog import STRUCTURE, OBLIGATIONS, FORMAT_POLICY
    from guavajam.structural_schema import StructuralValidator
    resource = files('guavajam.contracts').joinpath('schemas/catalog.schema.json')
    assert Path(str(resource)).is_relative_to(Path(sys.prefix)), 'Schema came from the checkout'
    assert json.loads(resource.read_text(encoding='utf-8')) == STRUCTURE
    assert FORMAT_POLICY == 'annotation'
    assert len(OBLIGATIONS) == 9
    value = {'schema':'guavajam.catalog.v1', 'hash_algorithm':'sha1', 'tip':'a' * 40,
             'editions':[{'revision':'a' * 40, 'tree':'b' * 40,
                          'published':'2026-02-30', 'message':'Installed declaration.'}]}
    # Calendar validity is a separate native behavior, not a format assertion.
    StructuralValidator(STRUCTURE, format_policy=FORMAT_POLICY).validate(value)
    try:
        catalog.validate(value)
    except catalog.CatalogError:
        pass
    else:
        raise AssertionError('Installed catalog lost its calendar obligation')
    value['editions'][0]['published'] = '2026-12-05'
    assert catalog.validate(value) is value
    assert catalog.encoded(value).endswith(OBLIGATIONS['catalog.encoding'].parameter('suffix').encode())


def contract_renderer(root):
    module_name = 'a_guavajam_native_contract_gfm_renderer'
    for unrelated in ('a_guavajam_static_website_generator', 'a_chatgpt_conversation_archive_gfm_extractor',
                      'guavajam_test_support'):
        assert importlib.util.find_spec(unrelated) is None, 'An unrelated authority leaked into the environment'
    import guavajam
    renderer = __import__(module_name)
    for module in (guavajam, renderer):
        assert Path(module.__file__).is_relative_to(Path(sys.prefix)), 'Runtime came from the checkout'
    # The qualification harness imports only developer codecs from this directory;
    # every runtime/grammar/render/GFM/signature operation uses installed wheels.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from release_contract.cli import read_parser
    from release_contract.readable import verify_cli_projection
    from importlib.metadata import version
    from guavajam.contracts.cli import asset_versions
    from guavajam.publication_commit import verify, citation
    from a_guavajam_native_contract_gfm_renderer.common import INPUT_SCHEMA, canonical
    parser = asset_versions(prog='guavajam asset-pin')
    repo = root / 'publisher'
    key = root / 'fixture-signing-key'
    run('ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-f', str(key))
    signers = root / 'fixture-allowed-signers'
    signers.write_text('fixture ' + key.with_suffix('.pub').read_text())
    run('git', 'init', '-q', '-b', 'main', str(repo))
    run('git', 'config', 'user.name', 'Contract Fixture', cwd=repo)
    run('git', 'config', 'user.email', 'fixture@example.org', cwd=repo)
    run('git', 'config', 'gpg.format', 'ssh', cwd=repo)
    run('git', 'config', 'user.signingkey', str(key), cwd=repo)
    records, locations, native_ids = [], [], []
    for generation in (1, 2):
        if generation == 2:
            parser.description = 'The installed grammar with a changed display description.'
        value = {'schema':INPUT_SCHEMA,'component':'guavajam','version':version('guavajam'),
                 'contract':read_parser(parser,['guavajam','asset-pin'])}
        source = root / ('input-' + str(generation) + '.json')
        source.write_bytes(canonical(value))
        output = root / ('gfm-' + str(generation))
        run(str(Path(sys.executable).with_name('a-guavajam-native-contract-gfm-renderer')),
            '--input', str(source), '--output', str(output))
        projection = verify_cli_projection(value, output)
        assert projection['native_facts'] == 53 and projection['documents'] == 5
        ledger = json.loads((output / 'RENDERING.json').read_text())
        for name in ledger['files']:
            target = repo / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((output / name).read_bytes())
        manuscript = repo / 'content/manuscript.md'
        first_by_document = {fact['document']:fact['anchor'] for fact in ledger['facts']}
        links = ''.join('- [Native CLI contract](' + name.removeprefix('content/') + '#' + anchor + ')\n'
                        for name, anchor in sorted(first_by_document.items()))
        manuscript.write_text('---\nschema: guavajam.work.v1\ntitle: Installed contracts\n'
            'author: Example Author\nlanguage: en\nrights: Apache-2.0\n---\n\n'
            '<a id="contracts"></a>\n## Installed CLI contracts\n\n' + links)
        run('git', 'add', 'content', cwd=repo)
        run('git', '-c', 'core.hooksPath=/dev/null', 'commit', '-S', '-m',
            'Qualify installed contracts ' + str(generation), cwd=repo)
        revision = run('git', 'rev-parse', 'HEAD', cwd=repo)
        record = verify(repo, revision, allowed_signers=signers, online_media=False)
        cited = {tuple(fact['coordinate']):citation(record, fact['anchor'], fact['document'])
                 for fact in ledger['facts']}
        for fact in ledger['facts']:
            item = cited[tuple(fact['coordinate'])]
            assert item['revision'] == revision
            assert item['document'] == fact['document'] and item['anchor'] == fact['anchor']
        for name in ledger['files']:
            committed = subprocess.check_output(['git','show',revision+':'+name], cwd=repo)
            assert committed == (output / name).read_bytes(), 'Publication changed a generated fact'
        records.append(record)
        locations.append({key:(item['document'],item['anchor']) for key,item in cited.items()})
        native_ids.append({tuple(fact['coordinate']):fact['native_sha256'] for fact in ledger['facts']})
    assert records[0]['revision'] != records[1]['revision']
    assert native_ids[0] != native_ids[1] and locations[0] == locations[1]
    # Both immutable editions and their exact anchors remain independently verifiable.
    for record in records:
        assert verify(repo, record['revision'], allowed_signers=signers, online_media=False) == record
    print('Installed native CLI -> inert renderer -> independently parsed GFM -> two signed fixture editions: 53 citable facts; stable locations.')


def main():
    root = Path.cwd()
    repo = root / 'publisher'
    package = sys.argv[1]
    assert importlib.util.find_spec('jsonschema') is None, 'Development-only conformance tooling leaked into the runtime'
    catalog_contract()
    renderer = 'a_guavajam_native_contract_gfm_renderer'
    if package == 'a-guavajam-native-contract-gfm-renderer':
        contract_renderer(root)
        return
    assert importlib.util.find_spec(renderer) is None, 'An unrelated optional authority was installed'
    view = package == 'a-guavajam-static-website-generator'
    extractor = 'a_chatgpt_conversation_archive_gfm_extractor'
    if package == 'a-chatgpt-conversation-archive-gfm-extractor':
        assert importlib.util.find_spec('a_guavajam_static_website_generator') is None
        module = __import__(extractor)
        assert Path(module.__file__).is_relative_to(Path(sys.prefix))
        source = root / 'conversations.json'
        source.write_text(json.dumps([{'id':'fixture','title':'Archive review','current_node':'reply',
            'mapping':{'root':{'parent':None,'message':None},'reply':{'parent':'root','message':{
            'author':{'role':'assistant'},'content':{'content_type':'text','parts':['A reviewed observation.']}}}}}]))
        assert json.loads(run(sys.executable, '-m', extractor, source, '--list')) == ['fixture','Archive review']
        output = root / 'review.md'
        run(sys.executable, '-m', extractor, source, '--conversation', 'fixture', '--output', output)
        from guavajam.supporting_gfm import load_gfm_record
        load_gfm_record(output)
        assert output.stat().st_mode & 0o777 == 0o600
        print('Installed archive extractor and GuavaJam contract independently verified.')
        return
    assert importlib.util.find_spec(extractor) is None, 'An unrelated optional authority was installed'
    if not view:
        assert importlib.util.find_spec('a_guavajam_static_website_generator') is None, 'GuavaJam installed the view'
    assert importlib.util.find_spec('guavajam_test_support') is None, 'test helpers leaked into a runtime distribution'
    import guavajam
    assert Path(guavajam.__file__).is_relative_to(Path(sys.prefix)), 'GuavaJam came from a checkout'
    resources = Path(guavajam.__file__).parent / 'resources'
    for name in ('storage/worker.js', 'storage/preview.mjs', 'storage/server.mjs',
                 'templates/work/manuscript.md', 'commands.mk'):
        assert (resources / name).is_file(), name
    if not repo.exists():
        key = root / 'signing-key'
        run('ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-f', str(key))
        config = root / 'publisher.gitconfig'
        for setting, value in [('user.name', 'Artifact Publisher'), ('user.email', 'fixture@example.org'),
                               ('gpg.format', 'ssh'), ('user.signingkey', str(key))]:
            run('git', 'config', '--file', str(config), setting, value)
        os.environ['GIT_CONFIG_GLOBAL'] = str(config)
        os.environ['GIT_CONFIG_SYSTEM'] = os.devnull
        signers = root / 'allowed-signers'
        signers.write_text('fixture ' + key.with_suffix('.pub').read_text())
        settings = root / 'bootstrap.env'
        settings.write_text('GUAVAJAM_REPO=example/publisher\n'
                            'GUAVAJAM_TITLE=Artifact Work\n'
                            'GUAVAJAM_AUTHOR=Example Author\n'
                            'GUAVAJAM_ALLOWED_SIGNERS=' + str(signers) + '\n'
                            'GUAVAJAM_TOOL_REF=' + '0' * 40 + '\n')
        run(sys.executable, '-m', 'guavajam', 'init', 'work', '--env', str(settings),
            '--output', str(repo), '--local', cwd=root)
        run('git', 'add', 'content', cwd=repo)
        run(sys.executable, '-m', 'guavajam', 'validate-sources', cwd=repo)
        run('git', 'commit', '-S', '-m', 'Publish the initial work', cwd=repo)
        # The CLI must read the caller's repository even from a nested directory.
        run(sys.executable, '-m', 'guavajam', 'validate-sources', cwd=repo / 'content')
    for command in ('assets-qualify', 'assets-release'):
        assert '--revision' in run(sys.executable, '-m', 'guavajam', command, '--help', cwd=repo)
    sha = run('git', 'rev-parse', 'HEAD', cwd=repo)
    qualified = json.loads(run(sys.executable, '-m', 'guavajam', 'assets-qualify',
                              '--revision', sha, cwd=repo))
    assert qualified['privately_verified'] and not qualified['public_delivery_verified']
    signers = root / 'allowed-signers'
    from guavajam.publication_commit import verify
    assert verify(repo, sha, allowed_signers=signers)['revision'] == sha
    from guavajam.source_archive import export, check
    archive = root / 'archive'
    if not archive.exists():
        export(repo, sha, archive, allowed_signers=signers)
    check(archive, sha, allowed_signers=signers)
    if view:
        from a_guavajam_static_website_generator.preview import build_preview
        preview = build_preview(repo, sha, root / 'draft-preview')
        assert not preview['publication'] and (root / 'draft-preview/PREVIEW.json').is_file()
        assert '--serve' in run(str(Path(sys.executable).with_name('a-guavajam-static-website-generator')), 'preview', '--help', cwd=repo)
        from a_guavajam_static_website_generator.renderer import render
        render(repo, sha, root / 'view', allowed_signers=signers)
        assert 'Artifact Work' in (root / 'view/index.html').read_text()
        assert (Path(__import__('a_guavajam_static_website_generator').__file__).parent / 'styles/reading.css').read_text() in (root / 'view/index.html').read_text()
    print('Installed ' + ('GuavaJam + generator' if view else 'GuavaJam alone') + ': signed source, resources and preservation verified.')


if __name__ == '__main__':
    main()
