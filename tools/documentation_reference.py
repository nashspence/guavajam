"""Generate/check inert core references from native owners; never publish or sign."""
from pathlib import Path
import argparse
from contextlib import contextmanager
import hashlib
import importlib
import json
import os
import re
import subprocess
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from guavajam.cli import COMMANDS
from guavajam.identifiers import RIGHTS, WORK_IDS
from guavajam.publication_ref import PUBLICATION_REF
from guavajam.resources import ROOT as RESOURCES
from guavajam.validate_sources import validate_work_fields, validate_repository, parse_document
from guavajam.source_ast import walk
from guavajam.supporting_gfm import load_gfm_record, record_path
from urllib.parse import urlsplit, unquote
from guavajam import asset_policy, catalog
import yaml

SCHEMA = 'guavajam.documentation-reference.v1'
SCOPE = 'guavajam.core.cli.v1'
MANIFEST = 'content/guavajam-reference.json'


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode()


def run(*args, cwd=ROOT):
    return subprocess.check_output(args, cwd=cwd, stderr=subprocess.PIPE, text=True).strip()


@contextmanager
def parser_environment():
    # Parser defaults must not capture a developer's runtime or credential settings.
    before = dict(os.environ)
    try:
        os.environ.clear()
        yield
    finally:
        os.environ.update(before)


def plain(value):
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, (list, tuple)):
        return [plain(item) for item in value]
    if value is None or isinstance(value, (bool, str, int, float)):
        return value
    raise ValueError('unsupported native parser value')


def parser_facts(parser):
    parser.formatter_class = lambda prog: argparse.HelpFormatter(prog, width=88)
    arguments, commands = [], {}
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            commands = {name: parser_facts(child) for name, child in action.choices.items()}
            continue
        arguments.append({'names': action.option_strings or [action.dest],
                          'required': action.required, 'nargs': action.nargs,
                          'default': plain(action.default),
                          'choices': None if action.choices is None else list(action.choices),
                          'type': getattr(action.type, '__name__', None),
                          'help': action.help})
    return {'help': parser.format_help(), 'arguments': arguments, 'subcommands': commands}


def native_facts():
    with parser_environment():
        commands = {name: parser_facts(importlib.import_module('guavajam.' + module).argument_parser(
                    prog='guavajam ' + name)) for name, module in COMMANDS.items()}
    sample = yaml.safe_load((RESOURCES / 'templates/work/manuscript.md').read_text().split('---', 2)[1])
    if validate_work_fields(Path('content/manuscript.md'), sample):
        raise ValueError('packaged work metadata fails the native validator')
    package = tomllib.loads((ROOT / 'pyproject.toml').read_text())['project']
    return {'scope': SCOPE, 'package': {'name': package['name'], 'version': package['version'],
            'entry_points': package['scripts']}, 'commands': commands,
            'source': {'work_schema': sample['schema'], 'rights': sorted(RIGHTS),
                       'work_identifiers': sorted(WORK_IDS), 'publication_ref': PUBLICATION_REF,
                       'catalog_schema': catalog.SCHEMA},
            'assets': {'image_mime_types': asset_policy.MIME,
                       'max_image_bytes': asset_policy.MAX_BYTES,
                       'max_assets': asset_policy.MAX_ASSETS,
                       'max_total_bytes': asset_policy.MAX_TOTAL_BYTES}}


def verified_tools():
    pins = tomllib.loads((ROOT / 'mise.toml').read_text())['tools']
    actual = {'python': '.'.join(map(str, sys.version_info[:3])),
              'uv': run('uv', '--version').split()[1],
              'pandoc': run('pandoc', '--version').splitlines()[0].split()[1]}
    if actual != {name: pins[name] for name in actual}:
        raise ValueError('reference generation requires the pinned native toolchain')
    return actual


def source_identity(repo=ROOT, *, working_copy=False):
    repo = Path(repo).resolve(strict=True)
    revision = run('git', 'rev-parse', '--verify', 'HEAD', cwd=repo)
    tree = run('git', 'rev-parse', 'HEAD^{tree}', cwd=repo)
    dirty = run('git', 'status', '--porcelain', '--untracked-files=normal', cwd=repo)
    if not working_copy:
        if dirty:
            raise ValueError('clean software source required; use --working-copy for an honest preview')
        return {'kind': 'clean-git', 'revision': revision, 'tree': tree}
    paths = subprocess.check_output(['git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z'], cwd=repo).split(b'\0')
    digest = hashlib.sha256()
    for raw in sorted(set(filter(None, paths))):
        path = repo / os.fsdecode(raw)
        if path.is_symlink() or not path.is_file():
            raise ValueError('working-copy reference requires regular source files')
        digest.update(raw + b'\0' + hashlib.sha256(path.read_bytes()).digest())
    return {'kind': 'working-copy', 'revision': None, 'base_revision': revision,
            'tree': tree, 'worktree_sha256': digest.hexdigest()}


def block(anchor, text):
    return '<a name="' + anchor + '"></a>\n\n' + text + '\n\n'


def document(title, abstract, body):
    return ('---\n' + yaml.safe_dump({'title': title, 'abstract': abstract}, sort_keys=False) + '---\n\n' + body.rstrip() + '\n').encode()


def table_cell(value):
    if value is None:
        return '—'
    return str(value).replace('|', r'\|').replace('\n', ' ')


def command_blocks(facts, prefix=''):
    body = block(prefix + 'usage', '```text\n' + facts['help'].rstrip() + '\n```')
    rows = ['| Argument | Required | Default | Choices | Type |', '| --- | --- | --- | --- | --- |']
    for a in facts['arguments']:
        rows.append('| ' + ' | '.join(table_cell(v) for v in [', '.join(a['names']),
                    'yes' if a['required'] else 'no', a['default'],
                    None if a['choices'] is None else ', '.join(a['choices']), a['type']]) + ' |')
    body += block(prefix + 'arguments', '\n'.join(rows))
    for name, child in facts['subcommands'].items():
        body += block('command-' + name + '-section', '## Subcommand: ' + name)
        body += command_blocks(child, name + '-')
    return body


def generated_files(facts):
    files = {}
    for name, command in facts['commands'].items():
        body = block('scope', 'Generated from the native `guavajam ' + name +
                     '` parser. This reference describes syntax; the manuscript explains tasks, trust, outputs and failures.')
        body += command_blocks(command)
        files['content/supporting/reference-command-' + name + '.md'] = document(
            'guavajam ' + name, 'Native command syntax and parser defaults.', body)
    body = block('scope', 'Generated from core package metadata, constants and a work sample checked by the native validator. '
                 'This is the declared core CLI scope; optional implementations own their commands and behavior.')
    body += block('facts', '```json\n' + encoded({k: v for k, v in facts.items() if k != 'commands'}).decode().rstrip() + '\n```')
    files['content/supporting/reference-source-contract.md'] = document(
        'Core source and package facts', 'Native core constants and validated metadata vocabulary.', body)
    return files


def generate(output, *, revision=None, working_copy=False):
    output = Path(output).expanduser().absolute()
    if output.exists() or output.is_symlink() or output.resolve() != output or output.is_relative_to(ROOT):
        raise ValueError('generate into a new external staging directory without symlink ancestors')
    origin = source_identity(working_copy=working_copy)
    if not working_copy and revision != origin['revision']:
        raise ValueError('select the exact clean software revision')
    tools = verified_tools()
    facts = native_facts()
    files = generated_files(facts)
    if source_identity(working_copy=working_copy) != origin:
        raise ValueError('software source changed during generation')
    manifest = {'schema': SCHEMA, 'scope': SCOPE, 'origin': {**origin, 'tools': tools},
                'facts': facts, 'files': {name: hashlib.sha256(raw).hexdigest() for name, raw in files.items()}}
    files[MANIFEST] = encoded(manifest)
    output.mkdir(parents=True, exist_ok=False)
    for name, raw in files.items():
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    return manifest


def check_generated(root, *, require_clean_origin=True, verify_origin=None):
    root = Path(root).expanduser().absolute()
    if root.resolve(strict=True) != root:
        raise ValueError('documentation source must not use symlink ancestors')
    path = root / MANIFEST
    if path.is_symlink() or path.resolve() != path.absolute() or not path.is_file() or path.stat().st_size > catalog.MAX_BYTES:
        raise ValueError('missing or unsafe generated reference manifest')
    raw_manifest = path.read_bytes()
    manifest = json.loads(raw_manifest)
    if not isinstance(manifest, dict) or raw_manifest != encoded(manifest):
        raise ValueError('generated reference manifest must have its exact canonical encoding')
    if set(manifest) != {'schema', 'scope', 'origin', 'facts', 'files'} or manifest['schema'] != SCHEMA or manifest['scope'] != SCOPE:
        raise ValueError('invalid generated reference manifest')
    origin = manifest['origin']
    if not isinstance(origin, dict):
        raise ValueError('invalid reference origin')
    clean = origin.get('kind') == 'clean-git'
    expected = {'kind', 'revision', 'tree', 'tools'} if clean else {'kind', 'revision', 'base_revision', 'tree', 'worktree_sha256', 'tools'}
    if set(origin) != expected or require_clean_origin and not clean:
        raise ValueError('accepted documentation requires clean software provenance')
    for key in ['tree', 'revision'] if clean else ['tree', 'base_revision']:
        if not isinstance(origin[key], str) or not re.fullmatch('[0-9a-f]{40}', origin[key]):
            raise ValueError('invalid reference origin identity')
    if not clean and (origin['kind'] != 'working-copy' or origin['revision'] is not None or
                      not re.fullmatch('[0-9a-f]{64}', origin['worktree_sha256'])):
        raise ValueError('invalid working-copy provenance')
    if not isinstance(origin['tools'], dict) or set(origin['tools']) != {'python', 'uv', 'pandoc'} or not all(
            isinstance(v, str) and re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', v) for v in origin['tools'].values()):
        raise ValueError('invalid origin tool evidence')
    facts = native_facts()
    files = generated_files(facts)
    # One explicit namespace covers the complete owned set, including unexpected extensions/subdirectories.
    owned = {p.relative_to(root).as_posix() for p in (root / 'content').rglob('reference-*')}
    owned |= {p.relative_to(root).as_posix() for p in (root / 'content').glob('guavajam-reference*')}
    if owned != set(files) | {MANIFEST}:
        raise ValueError('missing or unexpected generated reference output')
    if manifest['facts'] != facts or manifest['files'] != {name: hashlib.sha256(raw).hexdigest() for name, raw in files.items()}:
        raise ValueError('stale native reference facts')
    for name, raw in files.items():
        path = root / name
        if path.is_symlink() or path.resolve() != path.absolute() or not path.is_file() or path.read_bytes() != raw:
            raise ValueError('altered generated reference: ' + name)
    if verify_origin is None:
        check_current_origin(origin)
    else:
        verify_origin(manifest)
    return manifest


def check_current_origin(origin):
    clean = origin['kind'] == 'clean-git'
    selected = source_identity(working_copy=not clean)
    tools = verified_tools()
    if origin['tools'] != tools:
        raise ValueError('origin tool evidence differs from verified native tools')
    if clean:
        try:
            recorded_tree = run('git', 'rev-parse', '--verify', origin['revision'] + '^{tree}')
        except subprocess.SubprocessError as exc:
            raise ValueError('origin software revision is unavailable') from exc
        # Identical complete software trees permit a merge commit to retain its reviewed origin.
        if recorded_tree != origin['tree'] or selected['tree'] != origin['tree']:
            raise ValueError('origin differs from the selected clean software tree')
    elif {k: v for k, v in origin.items() if k != 'tools'} != selected:
        raise ValueError('working-copy origin differs from the actual source snapshot')


def check_work(root, *, require_clean_origin=True, verify_origin=None):
    manifest = check_generated(root, require_clean_origin=require_clean_origin, verify_origin=verify_origin)
    root = Path(root).absolute()
    paths = [p.relative_to(root) for p in (root / 'content').rglob('*') if p.is_file()]
    errors = validate_repository(root, paths, enforce_version=True)
    if errors:
        raise ValueError('assembled documentation fails native source validation: ' + '; '.join(errors))
    check_reading_graph(root, paths)
    return manifest


def check_reading_graph(root, paths):
    """Derive reachability from reviewed ordinary document links."""
    manuscript = Path('content/manuscript.md')
    documents = {p for p in paths if p == manuscript or record_path(p)}
    seen, pending = set(), [manuscript]
    while pending:
        path = pending.pop()
        if path in seen:
            continue
        seen.add(path)
        if path == manuscript:
            ast, errors = parse_document(root / path, path)
            if errors or ast is None:
                raise ValueError('documentation manuscript cannot be parsed')
        else:
            ast, *_ = load_gfm_record(root / path, root=root)
        for node in walk(ast['blocks']):
            if node.get('t') != 'Link':
                continue
            uri = urlsplit(node['c'][2][0])
            if uri.scheme or uri.netloc or not uri.path:
                continue
            destination = (root / path.parent / unquote(uri.path)).resolve().relative_to(root)
            if destination in documents and destination not in seen:
                pending.append(destination)
    if documents != seen:
        raise ValueError('unreachable documentation: ' + ', '.join(map(str, sorted(documents - seen))))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='operation', required=True)
    create = commands.add_parser('generate')
    create.add_argument('--output', type=Path, required=True)
    create.add_argument('--source-revision')
    create.add_argument('--working-copy', action='store_true')
    check = commands.add_parser('check')
    check.add_argument('--source', type=Path, required=True)
    check.add_argument('--allow-working-copy', action='store_true')
    args = parser.parse_args(argv)
    try:
        if args.operation == 'generate':
            generate(args.output, revision=args.source_revision, working_copy=args.working_copy)
        else:
            verified_tools()
            check_work(args.source, require_clean_origin=not args.allow_working_copy)
    except (ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        parser.exit(1, 'Documentation reference failed: ' + str(exc) + '\n')
    print('Core documentation reference:', args.operation, 'passed')


if __name__ == '__main__':
    main()
