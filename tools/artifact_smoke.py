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

def qualify_cli_paths(commands):
    """Run the actual installed boundary without provider or source prerequisites."""
    for command in commands:
        if command[:2]==("python","-m"):
            arguments=[sys.executable,"-I","-m",command[2]]
        else:
            arguments=[str(Path(sys.executable).with_name(command[0])),*command[1:]]
        help_text=run(*arguments,"--help")
        assert "usage:" in help_text and "options:" in help_text
        invalid=subprocess.run([*arguments,"--guavajam-invalid-option"],capture_output=True,text=True)
        assert invalid.returncode==2 and "error:" in invalid.stderr and not invalid.stdout


def optional_cli(root,component):
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from release_contract.consumer_cli import read_component
    from guavajam.contracts.encoding import canonical
    records=read_component(component,installed=True)
    commands=[tuple(item["contract"]["command"]) for item in records
              if item["contract"]["profile"]=="guavajam.argparse.v1"]
    from workspace import MODULES,GENERATOR_NAME
    commands.append(("python","-m",MODULES[component]))
    if component==GENERATOR_NAME:commands.append((component,))
    qualify_cli_paths(commands)
    (root/"NATIVE-CLI.json").write_bytes(canonical(records))


def contract_renderer(root):
    module_name = 'a_guavajam_native_contract_gfm_renderer'
    for unrelated in ('a_guavajam_static_website_generator', 'a_chatgpt_conversation_archive_gfm_extractor',
                      'guavajam_test_support'):
        assert importlib.util.find_spec(unrelated) is None, 'An unrelated authority leaked into the environment'
    import guavajam
    renderer = __import__(module_name)
    for module in (guavajam, renderer):
        assert Path(module.__file__).is_relative_to(Path(sys.prefix)), 'Runtime came from the checkout'
    # Runtime/grammar/render/GFM/signature operations use installed wheels.
    # Only the independently owned developer readout and verifier come from tools.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from copy import deepcopy
    from dataclasses import replace
    from release_contract import installed
    from release_contract import schema, behavior, package
    from release_contract.readable import verify_projection
    from release_contract.scope import check_source
    from release_contract.native import reader
    from guavajam.contracts.catalog import STRUCTURE
    from guavajam.publication_commit import verify, citation
    from a_guavajam_native_contract_gfm_renderer.common import canonical,digest,document_path
    scope = check_source(Path(__file__).resolve().parents[1])
    parsers, original_resources, original_obligations = installed.inputs()
    qualify_cli_paths(parsers)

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
    records, locations, native_ids, retained_contracts, native_packages = [], [], [], [], []
    for generation in (1, 2):
        resources, obligations = dict(original_resources), dict(original_obligations)
        if generation == 2:
            # Controlled fixture mutations exercise semantic changes and old
            # citations. They assert no product conformance or release authority.
            next(action for action in parsers[('guavajam','asset-pin')]._actions if '--retain-until' in action.option_strings).type = float
            changed = deepcopy(STRUCTURE)
            changed['properties']['editions']['maxItems'] += 1
            resources[STRUCTURE["$id"]] = json.dumps(changed)
            item = obligations['catalog.message-bytes']
            obligations[item.identifier] = replace(item,parameters=(('maximum_bytes',65535),))
        payload, contracts = installed.compile(parsers,resources,obligations,scope=scope)
        if retained_contracts:
            assert schema.compare(retained_contracts[0]['json-schema'][STRUCTURE['$id']],contracts['json-schema'][STRUCTURE['$id']],
                                  direction='accepted-input')['status'] == 'review-required'
            assert behavior.compare(retained_contracts[0]['behavior'],contracts['behavior'])['status'] == 'review-required'
        retained_contracts.append(contracts)
        encoded = canonical(payload)
        payload_file = root / ('CONTRACT-' + str(generation) + '.json')
        payload_file.write_bytes(encoded)
        assert canonical(package.decode(payload_file.read_bytes(),scope=scope)) == encoded
        if native_packages:
            comparison = package.compare(native_packages[0],payload,scope=scope,previous_usage=installed.qualification_usage(),current_usage=installed.qualification_usage())
            assert comparison['status'] == 'review-required'
            assert {change['kind'] for change in comparison['changes']} == {'cli','json-schema','behavior'}
            assert all(comparison['before'][name] != comparison['after'][name]
                       for name in ('native_payload','normative'))
        native_packages.append(payload)
        all_files, facts = {}, []
        for value in package.render_inputs(payload,scope=scope):
            contract = value['contract']
            kind,native_reader = reader(contract)
            identity = digest(canonical(value))
            source = root / ('input-' + str(generation) + '-' + identity + '.json')
            source.write_bytes(canonical(value))
            output = root / ('gfm-' + str(generation) + '-' + identity)
            run(str(Path(sys.executable).with_name('a-guavajam-native-contract-gfm-renderer')),
                '--input',str(source),'--output',str(output))
            projection = verify_projection(value,output)
            ledger = json.loads((output / 'RENDERING.json').read_text())
            native_facts = dict(native_reader.reader_facts(contract))
            assert projection['native_facts'] == len(native_facts)
            assert {tuple(fact['coordinate']):fact['native_sha256'] for fact in ledger['facts']} == {
                coordinate:digest(canonical(value)) for coordinate,value in native_facts.items()}
            if kind == 'cli':
                commands = {coordinate[:-1] for coordinate in native_facts
                            if coordinate[-2:] == ('command','description')}
                assert set(ledger['files']) == {
                    document_path(value['component'],kind,subject) for subject in commands}
            assert not (all_files.keys() & ledger['files'].keys()), 'Native profiles collided'
            for name in ledger['files']:
                all_files[name] = (output / name).read_bytes()
                target = repo / name
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(all_files[name])
            facts.extend(ledger['facts'])
        assert len({tuple(f['coordinate']) for f in facts}) == len(facts)
        first_by_document = {fact['document']:fact['anchor'] for fact in facts}
        links = ''.join('- [Native contract](' + name.removeprefix('content/') + '#' + anchor + ')\n'
                        for name,anchor in sorted(first_by_document.items()))
        manuscript = repo / 'content/manuscript.md'
        manuscript.write_text('---\nschema: guavajam.work.v1\ntitle: Installed contracts\n'
            'author: Example Author\nlanguage: en\nrights: Apache-2.0\n---\n\n'
            '<a id="contracts"></a>\n## Installed native contracts\n\n' + links)
        run('git','add','content',cwd=repo)
        run('git','-c','core.hooksPath=/dev/null','commit','-S','-m',
            'Qualify installed contracts ' + str(generation),cwd=repo)
        revision = run('git','rev-parse','HEAD',cwd=repo)
        record = verify(repo,revision,allowed_signers=signers,online_media=False)
        cited = {tuple(fact['coordinate']):citation(record,fact['anchor'],fact['document']) for fact in facts}
        for fact in facts:
            item = cited[tuple(fact['coordinate'])]
            assert item['revision'] == revision
            assert item['document'] == fact['document'] and item['anchor'] == fact['anchor']
        for name,raw in all_files.items():
            assert subprocess.check_output(['git','show',revision+':'+name],cwd=repo) == raw
        records.append(record)
        locations.append({key:(item['document'],item['anchor']) for key,item in cited.items()})
        native_ids.append({tuple(fact['coordinate']):fact['native_sha256'] for fact in facts})
    assert records[0]['revision'] != records[1]['revision'] and locations[0] == locations[1]
    changed = {key for key in native_ids[0] if native_ids[0][key] != native_ids[1][key]}
    assert changed == {
        ('guavajam','asset-pin','parameter','--retain-until','converter'),
        ('json-schema',STRUCTURE['$id'],'/properties/editions','maxItems'),
        ('behavior','catalog.message-bytes','parameter','maximum_bytes'),
    }
    for record in records:
        assert verify(repo,record['revision'],allowed_signers=signers,online_media=False) == record
    (root/"CORE-INPUTS.json").write_bytes(canonical(list(package.render_inputs(native_packages[0],scope=scope))))
    print('Installed native CLI, catalog schema and behavior -> canonical package -> inert GFM -> two signed fixture editions: '
          + str(len(native_ids[0])) + ' citable facts; stable locations and explicit review-required changes.')


def main():
    root = Path.cwd()
    repo = root / 'publisher'
    package = sys.argv[1]
    assert importlib.util.find_spec('jsonschema') is None, 'Development-only conformance tooling leaked into the runtime'
    catalog_contract()
    if package!='guavajam':optional_cli(root,package)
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
