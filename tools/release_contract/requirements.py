"""Select inert release-specific requirements independently of execution receipts.

The supported inventory is every own test* method in top-level classes of flat
tracked test*.py modules. Actual discovery must execute exactly that inventory.
Historical selection reads original Git blobs; it imports no old candidate code.
"""
import ast
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path, PurePosixPath
import re

from guavajam.contracts.encoding import digest
from guavajam.publication_protocol import blob, oid, run
from native_test_evidence import input_names, MAX_INPUTS
from .scope import parse_scope, safe_path, tracked_paths

PROFILE = 'guavajam.execution-requirements.v1'
SELECTION = 'flat-top-level-own-test-methods'
BINDING_PROFILE = 'guavajam.test-bindings.v1'
BINDINGS = 'tools/release_contract/bindings.py'
IDENTITY = re.compile(r'[A-Za-z_]\w*(?:[.][A-Za-z_]\w*){2,}\Z')


def fields(value, expected):
    if type(value) is not dict or value.keys() != set(expected):
        raise ValueError('missing or unowned execution-requirement fields')


def names(values):
    if (type(values) is not list or not values or len(values) > MAX_INPUTS
            or any(type(value) is not str or IDENTITY.fullmatch(value) is None for value in values)
            or len(set(values)) != len(values)):
        raise ValueError('requirements need nonempty unique declared test identities')
    return set(values)


def family(value, tests):
    fields(value, {'qualification_scope', 'obligations'})
    if (type(value['qualification_scope']) is not str
            or re.fullmatch(r'[a-z][a-z0-9-]{0,127}', value['qualification_scope']) is None
            or type(value['obligations']) is not dict or not value['obligations']):
        raise ValueError('unsupported conformance family')
    for identity, bound in value['obligations'].items():
        if (type(identity) is not str or re.fullmatch(r'[a-z][a-z0-9-]*(?:[.][a-z][a-z0-9-]*)+', identity) is None
                or not names(bound) <= tests):
            raise ValueError('obligation references an undeclared required test')


def validate(value):
    fields(value, {'profile', 'selection', 'components'})
    if (value['profile'] != PROFILE or value['selection'] != SELECTION
            or type(value['components']) is not dict or not value['components']):
        raise ValueError('unsupported execution requirements profile')
    for component, record in value['components'].items():
        if type(component) is not str or re.fullmatch(r'[a-z][a-z0-9-]*', component) is None:
            raise ValueError('unsupported conformance component')
        fields(record, {'test_root', 'tests', 'families'})
        safe_path(record['test_root'])
        selected = names(record['tests'])
        if record['tests'] != sorted(selected) or type(record['families']) is not dict:
            raise ValueError('requirements have ambiguous test or family ordering')
        owned = set()
        for name, item in record['families'].items():
            if type(name) is not str or re.fullmatch(r'[a-z][a-z0-9-]{0,63}', name) is None:
                raise ValueError('unsupported conformance family identity')
            family(item, selected)
            if owned & item['obligations'].keys():
                raise ValueError('duplicate conformance obligation ownership')
            owned.update(item['obligations'])
    return value


class Source:
    """One bounded read operation; only digest reuse lives within this selection."""
    def __init__(self, root, revision=None):
        self.root = Path(root).resolve(strict=True)
        self.revision = None if revision is None else oid(revision)
        self.digests, self.modes = {}, {}
        if self.revision is None:
            self.paths = tracked_paths(self.root)
        else:
            for entry in run(self.root, 'ls-tree', '-rz', '--full-tree', self.revision).split(b'\0'):
                if not entry:
                    continue
                header, name = entry.split(b'\t', 1)
                mode, kind, _ = header.split()
                relative = name.decode('utf-8')
                self.modes[relative] = mode.decode() if kind == b'blob' else 'unsupported'
            self.paths = tuple(sorted(self.modes))

    def read(self, name):
        safe_path(name)
        if name not in self.paths:
            raise ValueError('required source is absent from selected software')
        if self.revision is not None:
            if self.modes[name] not in {'100644', '100755'}:
                raise ValueError('requirements cannot follow historical links or submodules')
            raw = blob(self.root, self.revision, name, maximum=16*1024*1024)
        else:
            path = self.root / name
            if path.is_symlink() or not path.is_file() or path.resolve() != path:
                raise ValueError('requirements source must be an owned regular file')
            with path.open('rb') as stream:
                raw = stream.read(16*1024*1024+1)
            if len(raw) > 16*1024*1024:
                raise ValueError('requirements source exceeds the finite byte profile')
        self.digests[name] = digest(raw)
        return raw

    def hashes(self, selected):
        selected = set(selected)
        if len(selected) > MAX_INPUTS:
            raise ValueError('requirements source inventory exceeds its finite profile')
        for name in selected:
            if name not in self.digests:
                self.read(name)
        return {name: self.digests[name] for name in sorted(selected)}


def registry(raw):
    tree = ast.parse(raw)
    statements = [node for node in tree.body if not (isinstance(node, ast.Expr)
                  and isinstance(node.value, ast.Constant) and type(node.value.value) is str)]
    if (len(statements) != 1 or not isinstance(statements[0], ast.Assign)
            or len(statements[0].targets) != 1 or not isinstance(statements[0].targets[0], ast.Name)
            or statements[0].targets[0].id != 'BINDINGS'):
        raise ValueError('conformance registry must be one inert literal declaration')
    for node in ast.walk(statements[0].value):
        if isinstance(node, ast.Dict):
            keys = [key.value if isinstance(key, ast.Constant) and type(key.value) is str else None for key in node.keys]
            if None in keys or len(keys) != len(set(keys)):
                raise ValueError('ambiguous conformance registry key')
    value = ast.literal_eval(statements[0].value)
    fields(value, {'profile', 'families'})
    if value['profile'] != BINDING_PROFILE or type(value['families']) is not dict:
        raise ValueError('unsupported conformance binding profile')
    for item in value['families'].values():
        fields(item, {'component', 'qualification_scope', 'obligations'})
        if type(item['component']) is not str:
            raise ValueError('conformance registry component must be a literal identity')
    return value['families']


def declared_tests(raw, module):
    tree = ast.parse(raw)
    result = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            for member in node.body:
                if isinstance(member, ast.AsyncFunctionDef) and member.name.startswith('test'):
                    raise ValueError('async tests require an explicitly supported inventory profile')
                if isinstance(member, ast.FunctionDef) and member.name.startswith('test'):
                    result.append(module + '.' + node.name + '.' + member.name)
                elif not isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    if any(isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) and child.name.startswith('test')
                           for child in ast.walk(member)):
                        raise ValueError('conditional test definitions are outside the static inventory')
        elif not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if any(isinstance(child, ast.ClassDef) and any(
                    isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)) and method.name.startswith('test')
                    for method in child.body) for child in ast.walk(node)):
                raise ValueError('conditional test classes are outside the static inventory')
    if len(result) != len(set(result)):
        raise ValueError('duplicate declared test identity')
    return result


@dataclass(frozen=True)
class Selection:
    requirements: dict
    sources: dict
    tools: dict


def verifier_inputs(root, revision=None):
    source = Source(root, revision)
    return source.hashes(name for name in source.paths if name.startswith(('tools/', 'release/'))
                         or name in {'mise.toml', 'uv.lock', 'pyproject.toml'})


def select(root, *, components=None, revision=None):
    source = Source(root, revision)
    scope = parse_scope(source.read('release/contract.toml').decode('utf-8'))
    from workspace import component_test_roots
    roots = component_test_roots(source.root, scope)
    selected = set(roots) if components is None else set(components)
    if not selected or not selected <= roots.keys():
        raise ValueError('required executions have an unowned component')
    bindings = registry(source.read(BINDINGS))
    if any(item['component'] not in roots for item in bindings.values()):
        raise ValueError('conformance registry names an unowned component')
    records, inputs = {}, {}
    for component in sorted(selected):
        base = roots[component].relative_to(source.root).as_posix()
        ids = []
        for name in source.paths:
            path = PurePosixPath(name)
            if path.parent.as_posix() == base and fnmatchcase(path.name, 'test*.py'):
                if not path.stem.isidentifier():
                    raise ValueError('test module has no supported import identity')
                ids.extend(declared_tests(source.read(name), path.stem))
        records[component] = {'test_root': base, 'tests': sorted(ids), 'families': {
            name: {key: value for key, value in item.items() if key != 'component'}
            for name, item in bindings.items() if item['component'] == component}}
        inputs[component] = source.hashes(input_names(source.paths, base))
    requirements = validate({'profile': PROFILE, 'selection': SELECTION, 'components': records})
    tools = source.hashes({name for name in source.paths if name.startswith(('tools/', 'release/'))
                           or name in {'mise.toml', 'uv.lock', 'pyproject.toml'}})
    return Selection(requirements, inputs, tools)


def native_coverage(requirements, native):
    """Native obligations supply the denominator, independently of associations."""
    validate(requirements)
    for name, selected in requirements['components'].items():
        if name not in native['components']:
            raise ValueError('execution requirements have no native component owner')
        declared = set()
        for item in native['components'][name]['native']:
            if item['profile'] == 'guavajam.behavior.v1':
                if declared & item['obligations'].keys():
                    raise ValueError('duplicate native obligation ownership')
                declared.update(item['obligations'])
        associated = {identity for family in selected['families'].values() for identity in family['obligations']}
        if declared != associated:
            raise ValueError('native obligations and independently selected conformance associations differ')
