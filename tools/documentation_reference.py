"""Generate/check inert public-surface references from native owners; never publish or sign."""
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
from guavajam.supporting_metadata import document_frontmatter, split_frontmatter
from guavajam.validate_sources import META_REQUIRED, META_OPTIONAL
from guavajam.subject_metadata import SUBJECT_FIELDS
from guavajam.media import REQUIRED as MEDIA_REQUIRED, VIDEO as MEDIA_VIDEO
from guavajam.gateway_index import FIELDS as ASSET_FIELDS
from workspace import PROJECTS, PYTHON_PROJECTS, MODULES, GENERATOR_NAME, EXTRACTOR_NAME, ARCHIVER_NAME
from urllib.parse import urlsplit, unquote
from guavajam import asset_policy, catalog
import yaml

SCHEMA = 'guavajam.documentation-reference.v1'
SCOPE = 'guavajam.public-surface.v1'
MANIFEST = 'content/guavajam-reference.json'
WORKFLOW_COMPATIBILITY_FIELDS = ('os', 'host', 'architecture', 'shell', 'browser', 'storage')


def optional_facts():
    # Developer tooling reads each existing owner without changing installed dependencies.
    for name in (GENERATOR_NAME, EXTRACTOR_NAME):
        sys.path.insert(0, str(PYTHON_PROJECTS[name] / 'src'))
    try:
        generator = importlib.import_module(MODULES[GENERATOR_NAME] + '.renderer')
        commands = {name: parser_facts(importlib.import_module(MODULES[GENERATOR_NAME] + '.' + module)
                                       .argument_parser(prog=GENERATOR_NAME + ' ' + name))
                    for name, module in generator.COMMANDS.items()}
        extractor = parser_facts(importlib.import_module(MODULES[EXTRACTOR_NAME] + '.extractor')
                                 .argument_parser(prog=EXTRACTOR_NAME))
    finally:
        del sys.path[:2]
    return {'generator': commands, 'extractor': extractor}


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
                          'help': action.help,
                          'repeatable': isinstance(action, (argparse._AppendAction, argparse._AppendConstAction))})
    groups = [{'required': group.required,
               'members': [a.option_strings or [a.dest] for a in group._group_actions]}
              for group in parser._mutually_exclusive_groups]
    return {'description': ' '.join((parser.description or '').split()),
            'usage': parser.format_usage().strip(), 'context': ' '.join((parser.epilog or '').split()),
            'arguments': arguments,
            'groups': groups, 'subcommands': commands}


def native_facts():
    with parser_environment():
        commands = {name: parser_facts(importlib.import_module('guavajam.' + module).argument_parser(
                    prog='guavajam ' + name)) for name, module in COMMANDS.items()}
        optional = optional_facts()
    sample = yaml.safe_load((RESOURCES / 'templates/work/manuscript.md').read_text().split('---', 2)[1])
    if validate_work_fields(Path('content/manuscript.md'), sample):
        raise ValueError('packaged work metadata fails the native validator')
    package = tomllib.loads((ROOT / 'pyproject.toml').read_text())['project']
    distributions = {}
    for name, path in PYTHON_PROJECTS.items():
        data = tomllib.loads((path / 'pyproject.toml').read_text())['project']
        distributions[name] = {k: data[k] for k in ('version', 'requires-python', 'dependencies', 'scripts')}
    browser = json.loads((PROJECTS[ARCHIVER_NAME] / 'src/manifest.json').read_text())
    distributions[ARCHIVER_NAME] = {k: browser[k] for k in ('version', 'minimum_chrome_version', 'manifest_version', 'permissions')}
    return {'scope': SCOPE, 'optional': optional, 'distributions': distributions,
            'package': {'name': package['name'], 'version': package['version'],
            'entry_points': package['scripts']}, 'commands': commands,
            'source': {'work_schema': sample['schema'], 'rights': sorted(RIGHTS),
                       'work_identifiers': sorted(WORK_IDS), 'publication_ref': PUBLICATION_REF,
                       'catalog_schema': catalog.SCHEMA, 'required_metadata': sorted(META_REQUIRED),
                       'optional_metadata': sorted(META_OPTIONAL), 'subject_fields': sorted(SUBJECT_FIELDS),
                       'media_required': sorted(MEDIA_REQUIRED), 'media_video_fields': sorted(MEDIA_VIDEO),
                       'asset_pin_fields': sorted(ASSET_FIELDS)},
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


def document(title, abstract, body, *, component, version=None, document_type='specification'):
    metadata = [('type', document_type), ('component', component)]
    if version is not None:
        metadata.append(('version', version))
    metadata.append(('basis', 'generated'))
    return (document_frontmatter(title, abstract=abstract, metadata=metadata)
            + '<a name="metadata"></a>\n\n' + body.rstrip() + '\n').encode()


def table_cell(value):
    return str(value).replace('|', r'\|').replace('\n', ' ')


def literal(value):
    if isinstance(value, list):
        return ', '.join(literal(v) for v in value) or '—'
    if value is None or value == argparse.SUPPRESS:
        return '—'
    if isinstance(value, bool):
        return 'yes' if value else 'no'
    return '`' + table_cell(value) + '`'


def command_blocks(facts, prefix='', level=2):
    body = block(prefix + 'usage', '```text\n' + facts['usage'] + '\n```')
    members = {tuple(names) for group in facts['groups'] for names in group['members']}
    rows = ['| Argument | Meaning | Requirement | Default | Choices |',
            '| --- | --- | --- | --- | --- |']
    for a in facts['arguments']:
        if '-h' in a['names'] or a['help'] == argparse.SUPPRESS:
            continue
        requirement = ('See alternatives' if tuple(a['names']) in members else
                       'Required' if a['required'] else 'Optional')
        if a['repeatable']:
            requirement += '; repeatable'
        rows.append('| ' + ' | '.join([', '.join(literal(n) for n in a['names']),
                    table_cell(a['help'] or '—'), requirement, literal(a['default']),
                    literal(a['choices'])]) + ' |')
    if len(rows) > 2:
        body += block(prefix + 'arguments', '\n'.join(rows))
    for i, group in enumerate(facts['groups'], 1):
        body += block(prefix + 'alternatives-' + str(i),
                      ('Choose exactly one of ' if group['required'] else 'Choose at most one of ')
                      + '; '.join(' or '.join(literal(n) for n in names) for names in group['members']) + '.')
    for name, child in facts['subcommands'].items():
        body += block(prefix + name + '-section', '#' * level + ' ' + name)
        if child['description']:
            body += block(prefix + name + '-purpose', child['description'])
        body += command_blocks(child, prefix + name + '-', level + 1)
    return body


def generated_files(facts, *, document_type='specification'):
    files = {}
    def command_reference(prefix, name, command, component):
        title = component + ' ' + name if name else component
        abstract = command['description'] or 'Command invocation and accepted arguments.'
        path = 'content/supporting/' + prefix + (name + '.md' if name else '.md')
        files[path] = document(title, abstract, command_blocks(command),
                               component=component, version=facts['distributions'][component]['version'],
                               document_type=document_type)
    for name, command in facts['commands'].items():
        command_reference('reference-command-', name, command, 'guavajam')
    for name, command in facts['optional']['generator'].items():
        command_reference('reference-generator-', name, command, GENERATOR_NAME)
    command_reference('reference-extractor', '', facts['optional']['extractor'], EXTRACTOR_NAME)
    fields = facts['source']
    rows = ['| Declaration | Native values |', '| --- | --- |']
    for label, key in [('Work format', 'work_schema'), ('Publication ref', 'publication_ref'),
                       ('Catalog format', 'catalog_schema'), ('Required work fields', 'required_metadata'),
                       ('Additional work fields', 'optional_metadata'), ('Rights', 'rights'),
                       ('Work identifiers', 'work_identifiers'), ('Subject fields', 'subject_fields'),
                       ('Media fields', 'media_required'), ('Video-specific fields', 'media_video_fields'),
                       ('Asset pin fields', 'asset_pin_fields')]:
        rows.append('| ' + label + ' | ' + literal(fields[key]) + ' |')
    body = block('facts', '\n'.join(rows))
    assets = facts['assets']
    body += block('asset-limits', 'Image bytes: ' + str(assets['max_image_bytes']) +
                  '; asset count: ' + str(assets['max_assets']) + '; aggregate bytes: ' +
                  str(assets['max_total_bytes']) + '.')
    body += block('image-types', '| Extension | Media type |\n| --- | --- |\n' +
                  '\n'.join('| ' + literal(ext) + ' | ' + literal(mime) + ' |'
                            for ext, mime in sorted(assets['image_mime_types'].items())))
    files['content/supporting/reference-source-contract.md'] = document(
        'Source declarations', 'Source vocabulary and bounded image declarations used by the native validators.',
        body, component='guavajam', version=facts['package']['version'], document_type=document_type)
    rows = ['| Distribution | Version | Runtime |', '| --- | --- | --- |']
    for name, data in sorted(facts['distributions'].items()):
        runtime = ('Chrome ' + data['minimum_chrome_version'] + ' or later' if 'minimum_chrome_version' in data
                   else 'Python ' + data['requires-python'])
        rows.append('| ' + literal(name) + ' | ' + literal(data['version']) + ' | ' + table_cell(runtime) + ' |')
    body = block('versions', '\n'.join(rows))
    browser = facts['distributions'][ARCHIVER_NAME]
    body += block('browser-permissions', 'Browser manifest version ' + str(browser['manifest_version']) +
                  '; declared permissions: ' + literal(browser['permissions']) + '.')
    files['content/supporting/reference-distributions.md'] = document(
        'Software distributions', 'Coordinated software version, distribution names, runtime requirements and browser permissions.',
        body, component=sorted(facts['distributions']), document_type=document_type)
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
    # Historical origins may be compared only with independent origin regeneration.
    # Do not accept an old generated vocabulary from a current direct check.
    if verify_origin is not None and clean:
        legacy = generated_files(facts, document_type='contract element')
        if manifest['files'] == {name: hashlib.sha256(raw).hexdigest() for name, raw in legacy.items()}:
            files = legacy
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


def check_work(root, *, require_clean_origin=True, verify_origin=None, require_workflow_compatibility=False):
    manifest = check_generated(root, require_clean_origin=require_clean_origin, verify_origin=verify_origin)
    root = Path(root).absolute()
    paths = [p.relative_to(root) for p in (root / 'content').rglob('*') if p.is_file()]
    errors = validate_repository(root, paths, enforce_version=True)
    if errors:
        raise ValueError('assembled documentation fails native source validation: ' + '; '.join(errors))
    _, fields, _ = split_frontmatter((root / 'content/supporting/reference-distributions.md').read_text('utf-8'))
    legacy_types = dict(fields).get('type') == 'contract element'
    document_types = check_document_metadata(root, paths, manifest['files'],
                                            require_workflow_compatibility=require_workflow_compatibility,
                                            legacy_types=legacy_types)
    check_reading_graph(root, paths, document_types)
    check_first_work(root)
    return manifest


def check_document_metadata(root, paths, generated, *, require_workflow_compatibility=False, legacy_types=False):
    # This is this work's editorial check, not a new GuavaJam source rule.
    document_types = {}
    for path in paths:
        if not record_path(path):
            continue
        _, fields, _ = split_frontmatter((root / path).read_text('utf-8'))
        if any(key != key.lower() for key, _ in fields):
            raise ValueError('documentation metadata labels must be lowercase: ' + path.as_posix())
        metadata = dict(fields)
        kind = metadata.get('type')
        vocabulary = {'guided workflow': 'workflow', 'contract element': 'specification'} if legacy_types else {'workflow': 'workflow', 'specification': 'specification'}
        if not isinstance(kind, str) or kind not in vocabulary:
            raise ValueError('incorrect documentation type: ' + path.as_posix())
        kind = vocabulary[kind]
        expected = 'generated' if path.as_posix() in generated else 'authored'
        if metadata.get('basis') != expected:
            raise ValueError('incorrect documentation basis: ' + path.as_posix())
        if expected == 'generated' and kind != 'specification':
            raise ValueError('generated documentation must be a specification: ' + path.as_posix())
        components = metadata.get('component')
        components = components if isinstance(components, list) else [components]
        if not components or any(component not in PROJECTS for component in components):
            raise ValueError('incorrect documentation component: ' + path.as_posix())
        if kind == 'workflow' and require_workflow_compatibility:
            check_workflow_compatibility(metadata, path)
        document_types[path] = kind
    return document_types


def check_workflow_compatibility(metadata, path):
    # One case per workflow avoids inventing combinations from independent lists.
    # Historical editions can still be checked under their original convention.
    if 'observed on' in metadata:
        raise ValueError('workflow compatibility and observations must use the same conditions: ' + path.as_posix())
    for name in WORKFLOW_COMPATIBILITY_FIELDS:
        if name in ('host', 'browser', 'storage') and name not in metadata:
            continue
        value = metadata.get(name)
        if (not isinstance(value, str) or not value or value != value.strip()
                or value.splitlines() != [value] or value != value.lower()):
            raise ValueError('workflow compatibility requires one lowercase ' + name + ': ' + path.as_posix())


def first_work_cells():
    source = (ROOT / 'tests/repository/first_work.sh').read_text('utf-8')
    return [part.split('\n', 1)[1].rstrip('\n') for part in source.split('# cell ')[1:]]


def check_first_work(root):
    # Treat the work as data. Only the trusted software-side fixture is executed.
    path = root / 'content/supporting/guide-compose.md'
    if not path.exists():
        return
    ast, *_ = load_gfm_record(path, root=root)
    cells = [node['c'][1].rstrip('\n') for node in walk(ast['blocks'])
             if node['t'] == 'CodeBlock' and node['c'][0][1] == ['bash']]
    if cells != first_work_cells():
        raise ValueError('first-work command cells differ from the native exercised fixture')


def check_reading_graph(root, paths, document_types):
    """Check this software work's entry points and supporting reading paths."""
    manuscript = Path('content/manuscript.md')
    documents = {p for p in paths if p == manuscript or record_path(p)}
    links = {path: set() for path in documents}
    for path in documents:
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
            if destination in documents:
                links[path].add(destination)
    workflows = {path for path, kind in document_types.items() if kind == 'workflow'}
    contracts = {path for path, kind in document_types.items() if kind == 'specification'}
    if not workflows:
        raise ValueError('documentation needs a workflow')
    missing = workflows - links[manuscript]
    if missing:
        raise ValueError('workflows missing from manuscript: ' + ', '.join(map(str, sorted(missing))))
    seen, pending = set(), list(workflows)
    while pending:
        path = pending.pop()
        if path in seen:
            continue
        seen.add(path)
        # Returning to the manuscript must not make a contract appear to have
        # workflow context. Supporting cross-links can lead to deeper detail.
        pending.extend(links[path] - seen - {manuscript})
    if missing := contracts - seen:
        raise ValueError('specifications unreachable from workflows: ' +
                         ', '.join(map(str, sorted(missing))))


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
    check.add_argument('--require-workflow-compatibility', action='store_true',
                       help='require one declared environment per workflow; use for current workflow qualification')
    args = parser.parse_args(argv)
    try:
        if args.operation == 'generate':
            generate(args.output, revision=args.source_revision, working_copy=args.working_copy)
        else:
            verified_tools()
            check_work(args.source, require_clean_origin=not args.allow_working_copy,
                       require_workflow_compatibility=args.require_workflow_compatibility)
    except (ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        parser.exit(1, 'Documentation reference failed: ' + str(exc) + '\n')
    print('Documentation reference:', args.operation, 'passed')


if __name__ == '__main__':
    main()
