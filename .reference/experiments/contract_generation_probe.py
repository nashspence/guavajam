"""Reference-only projection probe. Run against the pinned checkout or exact blob subset.
No repository imports, command execution, publishing, or production schema claims.
"""
import argparse
import ast
import contextlib
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import tomllib

BASE = 'c03796e3bae2ba57f8d93909badb8a8dcb580f13'
URL = 'https://github.com/nashspence/guavajam/blob/' + BASE + '/'
CORE = 'src/guavajam/'
GEN = 'some-implementations/a-guavajam-static-website-generator/pyproject.toml'
EXT = 'some-implementations/a-chatgpt-conversation-archive-gfm-extractor/pyproject.toml'
ARC = 'some-implementations/a-chatgpt-conversation-archiver-browser-extension/src/manifest.json'
INPUTS = {
    CORE + 'cli.py': '66188b7c15e4f8069620a9db02e16a7e09f59388',
    CORE + 'export_catalog.py': 'a77675ebb2a258bfa97e1651dd1a52c829521bd7',
    CORE + 'identifiers.py': '9567d10a695a7dd815560ccf7daf50c1b6d72fef',
    'pyproject.toml': '3c83ee1e4b8cb367d305275d968b5489a352a001',
    GEN: '227fc57501144b7b2c17f78ed5c309b799f6b90f',
    EXT: 'b45c685d60e8e4408b597983cc9697477d9f970d',
    ARC: '2cf6cc8638fea17be8a4c08ed895e982b59ba6f7',
}


def encoded(data):
    return (json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False) + '\n').encode()


def git_blob(data):
    return hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()


def read_inputs(root):
    result = {}
    for path, expected in INPUTS.items():
        data = (root / path).read_bytes()
        if git_blob(data) != expected:
            raise ValueError('not the inspected native blob: ' + path)
        result[path] = data.decode('utf-8')
    return result


def assignment(tree, name):
    matches = [n for n in tree.body if isinstance(n, ast.Assign)
               and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
               and n.targets[0].id == name]
    if len(matches) != 1:
        raise ValueError('ambiguous native declaration: ' + name)
    return matches[0]


def declared_set(tree, name):
    value = assignment(tree, name).value
    if not (isinstance(value, ast.Call) and isinstance(value.func, ast.Name)
            and value.func.id == 'frozenset' and len(value.args) == 1 and not value.keywords):
        raise ValueError('unhandled set declaration: ' + name)
    return sorted(ast.literal_eval(value.args[0]))


def parser_from_prefix(source):
    """Interpret only whitelisted literal parser construction for ONE command.
    Production should expose a side-effect-free native parser factory instead.
    """
    tree = ast.parse(source)
    main, = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main']
    env = {}

    def value(node):
        if isinstance(node, ast.Name):
            if node.id == 'Path':
                return Path
            if node.id == '__doc__':
                return ast.get_docstring(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'Path':
            if len(node.args) == 1 and not node.keywords:
                return Path(ast.literal_eval(node.args[0]))
        return ast.literal_eval(node)

    for stmt in main.body:
        target = None
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
            target, call = stmt.targets[0].id, stmt.value
        elif isinstance(stmt, ast.Expr):
            call = stmt.value
        else:
            raise ValueError('unhandled parser-prefix statement')
        if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Attribute) or not isinstance(call.func.value, ast.Name):
            raise ValueError('unhandled parser-prefix call')
        owner, method = call.func.value.id, call.func.attr
        if owner == 'parser' and method == 'parse_args':
            return env['parser']
        args = [value(a) for a in call.args]
        kwargs = {k.arg: value(k.value) for k in call.keywords}
        if owner == 'argparse' and method == 'ArgumentParser' and target == 'parser':
            result = argparse.ArgumentParser(prog='guavajam catalog-export', **kwargs)
        elif owner in env and method in {'add_argument', 'add_mutually_exclusive_group'}:
            result = getattr(env[owner], method)(*args, **kwargs)
        else:
            raise ValueError('unhandled parser operation: ' + owner + '.' + method)
        if target:
            env[target] = result
    raise ValueError('missing parser boundary')


def literal(v):
    if isinstance(v, Path):
        return v.as_posix()
    if v is None or isinstance(v, (str, int, bool, list)):
        return v
    raise ValueError('unhandled parser value')


def project(sources):
    cli = ast.parse(sources[CORE + 'cli.py'])
    commands = ast.literal_eval(assignment(cli, 'COMMANDS').value)
    if not isinstance(commands, dict) or any(not isinstance(k, str) or not isinstance(v, str) for k, v in commands.items()):
        raise ValueError('unexpected command dispatch')
    identifiers = ast.parse(sources[CORE + 'identifiers.py'])
    parser = parser_from_prefix(sources[CORE + 'export_catalog.py'])
    arguments = [{
        'options': a.option_strings, 'dest': a.dest, 'required': a.required,
        'default': literal(a.default), 'nargs': a.nargs,
        'action': {argparse._StoreAction: 'store', argparse._AppendAction: 'append'}[type(a)],
        'value-kind': 'path' if a.type is Path else 'text',
    } for a in parser._actions if a.dest != 'help']
    groups = [{'required': g.required, 'members': sorted(a.dest for a in g._group_actions)}
              for g in parser._mutually_exclusive_groups]
    packages = {}
    for path in ('pyproject.toml', GEN, EXT):
        p = tomllib.loads(sources[path])['project']
        packages[p['name']] = {k: p[k] for k in ('version', 'license', 'requires-python', 'dependencies', 'scripts')}
    browser = json.loads(sources[ARC])
    return {
        'coverage': {'core-dispatch': len(commands), 'detailed-core-commands': 1,
                     'other-core-commands-unclassified': sorted(set(commands) - {'catalog-export'}),
                     'python-api': 'not inspected or declared by this probe',
                     'optional-cli-details': 'not inspected', 'record-schema-and-behavior': 'not inspected'},
        'commands': sorted(commands), 'catalog-export': {'arguments': arguments, 'mutually-exclusive': groups},
        'rights': declared_set(identifiers, 'RIGHTS'), 'work-identifiers': declared_set(identifiers, 'WORK_IDS'),
        'release-facts': {'python-distributions': packages,
                          'browser-extension': {k: browser[k] for k in ('name', 'version', 'manifest_version', 'minimum_chrome_version', 'permissions', 'action')}},
    }


def trace(sources):
    return {'source_commit': BASE if all(git_blob(raw.encode()) == INPUTS[path]
                                         for path, raw in sources.items()) else None,
             'dispatch_targets': ast.literal_eval(assignment(ast.parse(sources[CORE + 'cli.py']), 'COMMANDS').value),
             'inputs': {path: {'git_blob': git_blob(raw.encode()),
             'sha256': hashlib.sha256(raw.encode()).hexdigest()} for path, raw in sorted(sources.items())},
             'owners': {'commands': CORE + 'cli.py#COMMANDS',
                        'catalog-export': CORE + 'export_catalog.py#main',
                        'rights': CORE + 'identifiers.py#RIGHTS',
                        'work-identifiers': CORE + 'identifiers.py#WORK_IDS',
                        'release-facts': ['pyproject.toml', GEN, EXT, ARC]},
             'scope': 'reference-only partial projection; no public Python or full schema/behavior claims'}


def render(projection):
    """Ordinary supporting GFM. Stable semantic anchors, not digest or line IDs."""
    out = ['---', 'title: Generated contract reference (experimental subset)', '---', '']
    anchors = set()

    def block(anchor, text):
        if anchor in anchors or not re.fullmatch('[a-z][a-z0-9]*(?:-[a-z0-9]+)*', anchor):
            raise ValueError('duplicate or invalid anchor')
        anchors.add(anchor)
        out.extend([f'<a name="{anchor}"></a>', '', text, ''])

    # Supplement download links belong in the manuscript, not supporting GFM.
    block('scope', 'Experimental partial reference from [exact code revision](' + URL.replace('/blob/', '/tree/').rstrip('/') + '). This is not a public compatibility declaration.')
    for name in projection['commands']:
        block('command-' + name, f'**`guavajam {name}`** — declared core command. [Dispatcher source]({URL}{CORE}cli.py).')
    for a in projection['catalog-export']['arguments']:
        block('catalog-export-' + a['dest'].replace('_', '-'),
              '**' + ', '.join('`' + opt + '`' for opt in a['options']) + '** — default `'
              + json.dumps(a['default'], ensure_ascii=False) + '`; action `' + a['action']
              + '`; individually required: ' + str(a['required']).lower() + '. [Owner](' + URL + CORE + 'export_catalog.py).')
    block('catalog-export-trust', ('Required' if projection['catalog-export']['mutually-exclusive'][0]['required'] else 'Optional') + ' mutually exclusive group: ' + ', '.join('`' + x + '`' for x in projection['catalog-export']['mutually-exclusive'][0]['members']) + '.')
    block('work-rights', 'Accepted rights declarations: ' + ', '.join('`' + x + '`' for x in projection['rights']) + '. [Owner](' + URL + CORE + 'identifiers.py).')
    block('work-identifiers', 'Accepted work identifier keys: ' + ', '.join('`' + x + '`' for x in projection['work-identifiers']) + '.')
    for name, pkg in sorted(projection['release-facts']['python-distributions'].items()):
        block('distribution-' + name, f'**`{name}`** — version `{pkg["version"]}`; Python `{pkg["requires-python"]}`; entry point `{next(iter(pkg["scripts"].values()))}`.')
    browser = projection['release-facts']['browser-extension']
    block('browser-extension', f'**`{browser["name"]}`** — version `{browser["version"]}`; permissions ' + ', '.join('`' + x + '`' for x in browser['permissions']) + '.')
    return '\n'.join(out).encode(), sorted(anchors)


def files(sources):
    p = project(sources)
    markdown, anchors = render(p)
    return {'content/supporting/contract-reference.md': markdown,
            'content/reference/contract.json': encoded(p), 'trace.json': encoded(trace(sources))}, anchors


def check(name, condition):
    if not condition:
        raise AssertionError(name)
    print('PASS', name)


def verify_candidate(expected, candidate):
    if expected != candidate:
        raise ValueError('generated reference differs from native projection')


def rejects(call, exception=ValueError):
    try:
        call()
    except exception:
        return True
    return False


def run(root, output, pandoc=False):
    sources = read_inputs(root)
    check('all seven native source blobs match pinned commit', len(sources) == 7)
    p = project(sources)
    product, anchors = files(sources)
    check('deterministic bytes across input ordering', product == files(dict(reversed(list(sources.items()))))[0])
    check('17 core command dispatch entries, explicitly partial detail coverage', len(p['commands']) == 17 and len(p['coverage']['other-core-commands-unclassified']) == 16)
    check('native rights and identifier sets', len(p['rights']) == 5 and len(p['work-identifiers']) == 4)
    check('three Python distributions and independent browser extension', len(p['release-facts']['python-distributions']) == 3 and p['release-facts']['browser-extension']['permissions'] == ['activeTab', 'scripting'])
    parser = parser_from_prefix(sources[CORE + 'export_catalog.py'])
    args = parser.parse_args(['--ssh-allowed-signers', 'external-signers'])
    check('reconstructed native parser defaults and Path conversion', args.ref == 'refs/heads/main' and args.output == Path('.build/guavajam/CATALOG.json') and args.ssh_allowed_signers == Path('external-signers'))
    with contextlib.redirect_stderr(io.StringIO()):
        check('required trust group rejects absent policy', rejects(lambda: parser.parse_args([]), SystemExit))
        check('mutually exclusive trust group rejects both policies', rejects(lambda: parser.parse_args(['--ssh-allowed-signers', 'file', '--trusted-gpg-fingerprint', 'abc']), SystemExit))
    key = CORE + 'export_catalog.py'
    changed = dict(sources); changed[key] = changed[key].replace("default='refs/heads/main'", "default='refs/heads/guavajam'")
    revised, revised_anchors = files(changed)
    check('ref default mutation changes reference bytes, not semantic anchors', revised != product and revised_anchors == anchors and project(changed)['catalog-export'] != p['catalog-export'])
    check('stale generated reference rejected', rejects(lambda: verify_candidate(revised, product)))
    changed = dict(sources); changed[key] = changed[key].replace('required=True)', 'required=False)')
    check('trust requirement mutation changes semantic projection and GFM', project(changed)['catalog-export'] != p['catalog-export'] and render(project(changed))[0] != product['content/supporting/contract-reference.md'])
    changed = dict(sources); changed[key] += '\n# Trace-only source change\n'
    check('trace-only mutation changes provenance not semantic data', project(changed) == p and trace(changed) != trace(sources) and trace(changed)['source_commit'] is None)
    changed = dict(sources); changed[CORE + 'cli.py'] = changed[CORE + 'cli.py'].replace("'catalog-export': 'export_catalog'", "'catalog-export': 'new_export_owner'")
    check('dispatch owner refactor changes trace not semantic command set', project(changed) == p and trace(changed) != trace(sources))
    changed = dict(sources); changed[CORE + 'cli.py'] = changed[CORE + 'cli.py'].replace("'resources': 'starters',", "'resources': 'starters', 'new-command': 'new_module',")
    check('new command detected as unclassified, not falsely covered', 'new-command' in project(changed)['coverage']['other-core-commands-unclassified'])
    changed = dict(sources); changed[CORE + 'identifiers.py'] = changed[CORE + 'identifiers.py'].replace('"CC0-1.0"', '"CC0-1.0", "Apache-2.0"')
    check('new rights declaration changes projection', 'Apache-2.0' in project(changed)['rights'])
    changed = dict(sources); changed[key] = changed[key].replace('type=Path, default=Path', 'type=unknown_factory(), default=Path', 1)
    check('unsupported dynamic parser expression fails closed', rejects(lambda: project(changed)))
    tampered = dict(product); tampered['content/supporting/contract-reference.md'] += b'Changed\n'
    check('authored alteration of generated reference fails byte check', rejects(lambda: verify_candidate(product, tampered)))
    check('stable distinct supporting block anchors', len(anchors) == 31 and len(set(anchors)) == len(anchors))
    if pandoc:
        md = product['content/supporting/contract-reference.md'].decode()
        body = md.split('---\n', 2)[2].lstrip('\n')
        ast_data = json.loads(subprocess.check_output(['pandoc', '--fail-if-warnings', '--from', 'gfm+tex_math_dollars+raw_html', '--to', 'json'], input=body.encode()))
        blocks = ast_data['blocks']
        observed = []
        for a, b in zip(blocks[::2], blocks[1::2]):
            # Depending on Pandoc, standalone <a name> is RawBlock or Para with RawInline.
            raw = a['c'][1] if a['t'] == 'RawBlock' else ''.join(x['c'][1] for x in a['c'] if x['t'] == 'RawInline')
            match = re.fullmatch(r'<a name="([a-z0-9-]+)"></a>\s*', raw)
            if not match or b['t'] != 'Para':
                raise AssertionError((a, b))
            observed.append(match[1])
        check('real Pandoc parses one standalone anchor per paragraph', sorted(observed) == anchors and len(blocks) == len(anchors)*2)
    output.mkdir(parents=True, exist_ok=False)
    for path, data in product.items():
        target = output / path; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(data)
    print('OUTPUT', json.dumps({path: {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()} for path, data in sorted(product.items())}, sort_keys=True))
    print('LIMITATION: partial source/argparse/Pandoc probe, not native GuavaJam validation or full repository toolchain qualification')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--pandoc', action='store_true')
    args = parser.parse_args()
    run(args.source, args.output, args.pandoc)
