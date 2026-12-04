"""Record the fixed Browser search setup workflow without executing documentation."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shlex
import shutil
import subprocess
import sys
import tomllib

from workflow_session import posix_shell


COMMANDS = (
    'cd "$SOFTWARE"',
    'MISE_DISABLE_TOOLS= mise install node',
    'MISE_DISABLE_TOOLS= mise exec -- node --version',
    'MISE_DISABLE_TOOLS= mise exec -- npm ci --omit=dev --ignore-scripts --no-audit --no-fund',
    'export GUAVAJAM_SQLITE_WASM_DIR="$SOFTWARE/node_modules/@sqlite.org/sqlite-wasm/dist"',
    'ls "$GUAVAJAM_SQLITE_WASM_DIR/index.mjs" "$GUAVAJAM_SQLITE_WASM_DIR/sqlite3.wasm"',
    'export GUAVAJAM_REQUIRE_SEARCH=1',
)
ANCHORS = ('software-directory', 'install-node', 'check-node', 'install-runtime',
           'runtime-directory', 'runtime-files', 'require-search')


def check_guide(guide):
    """Compare inert reader commands and anchors with the independently owned fixture."""
    from guavajam.source_ast import walk
    from guavajam.supporting_gfm import load_gfm_record
    guide = guide.resolve(strict=True)
    ast, anchors, *_ = load_gfm_record(guide, root=guide.parents[2])
    def commands(blocks):
        return tuple(node['c'][1] for node in walk(blocks)
                     if node['t'] == 'CodeBlock' and node['c'][0][1] == ['sh'])
    if commands(ast['blocks']) != COMMANDS:
        raise ValueError('Browser search setup commands differ from the trusted fixture')
    for anchor, command in zip(ANCHORS, COMMANDS):
        if anchor not in anchors or commands(ast['blocks'][anchors[anchor]]) != (command,):
            raise ValueError('Browser search setup command anchor differs: ' + anchor)


def compatibility(os_release, architecture):
    """Name only the single environment in which this process actually ran."""
    system = {}
    for line in os_release.splitlines():
        if '=' in line and not line.startswith('#'):
            name, value = line.split('=', 1)
            fields = shlex.split(value)
            if len(fields) == 1:
                system[name] = fields[0]
    if not system.get('ID') or not system.get('VERSION_ID'):
        raise ValueError('The operating system must identify its name and version')
    return {'os': (system['ID'] + ' ' + system['VERSION_ID']).lower(),
            'architecture': {'x86_64': 'x86-64', 'aarch64': 'arm64'}.get(architecture, architecture),
            'shell': Path(posix_shell()).resolve().name}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(args, *, cwd, env, timeout=600):
    result = subprocess.run(args, cwd=cwd, env=env, text=True, capture_output=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(f'{args[0]} failed ({result.returncode}): {result.stderr}')
    return result.stdout.strip()


def record(software, output):
    software = software.resolve(strict=True)
    output = output.resolve()
    if output.exists():
        raise ValueError('Choose a new output directory')
    if output.is_relative_to(software):
        raise ValueError('Record evidence outside the software checkout')
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(('S3_', 'AWS_', 'BACKBLAZE_', 'CLOUDFLARE_', 'GUAVAJAM_PUBLISHER_'))
           and k not in {'GUAVAJAM_SQLITE_WASM_DIR', 'GUAVAJAM_REQUIRE_SEARCH', 'PYTHONPATH', 'PYTHONHOME',
                         'ENV', 'BASH_ENV'}}
    env['GIT_TERMINAL_PROMPT'] = '0'
    if run(['git', 'status', '--porcelain=v1'], cwd=software, env=env):
        raise ValueError('Choose an exact clean software checkout')
    if (software / 'node_modules').exists():
        raise ValueError('The selected software must start without node_modules')
    revision = run(['git', 'rev-parse', 'HEAD'], cwd=software, env=env)
    tree = run(['git', 'rev-parse', 'HEAD^{tree}'], cwd=software, env=env)
    pins = tomllib.loads((software / 'mise.toml').read_text())['tools']
    mise = Path(shutil.which('mise') or '').resolve(strict=True)
    shell = posix_shell()
    roots = {name: run([str(mise), 'where', name + '@' + pins[name]], cwd=software, env=env)
             for name in ('python', 'uv', 'pandoc')}
    output.mkdir(parents=True)
    cells = output / 'cells'; cells.mkdir()
    state = output / 'mise'
    env.update({
        'PATH': str(mise.parent) + os.pathsep + env['PATH'],
        'MISE_DATA_DIR': str(state / 'data'),
        'MISE_CONFIG_DIR': str(state / 'config'),
        'MISE_CACHE_DIR': str(state / 'cache'),
        'MISE_STATE_DIR': str(state / 'state'),
        'MISE_DISABLE_TOOLS': 'node',
        'SOFTWARE': str(software), 'RECORD': str(cells),
    })
    preparation = []
    commands = [[str(mise), 'trust', str(software / 'mise.toml')]]
    commands += [[str(mise), 'link', name + '@' + pins[name], root] for name, root in roots.items()]
    commands += [[str(mise), 'exec', '--', 'uv', 'sync', '--locked', '--package', 'guavajam',
                  '--package', 'a-guavajam-static-website-generator', '--no-dev']]
    for command in commands:
        result = subprocess.run(command, cwd=software, env=env, text=True, capture_output=True, timeout=600)
        preparation.append({'args': command, 'exit_code': result.returncode,
                            'stdout': result.stdout, 'stderr': result.stderr})
        if result.returncode:
            (output / 'preparation.json').write_text(json.dumps(preparation, indent=2) + '\n')
            raise RuntimeError('Base-tool preparation failed; see preparation.json')
    python = software / '.venv/bin/python'
    before = run([str(python), '-c', 'from a_guavajam_static_website_generator.search_index import _runtime_files; '
                  'import json; print(json.dumps(_runtime_files()))'], cwd=software, env=env)
    if json.loads(before) != {} or (state / 'data/installs/node').exists():
        raise ValueError('The isolated search runtime must initially be absent')
    versions = {}
    for name in ('python', 'uv', 'pandoc'):
        versions[name] = run([str(mise), 'exec', '--', name, '--version'], cwd=software, env=env)
    versions['mise'] = run([str(mise), '--version'], cwd=software, env=env)
    versions['shell_path'] = str(Path(shell).resolve())
    driver = '''set -eu
record_cell() {
    number="$1"
    command="$2"
    printf '%s\\n' "$command" > "$RECORD/$number.command"
    set +e
    eval "$command" > "$RECORD/$number.stdout" 2> "$RECORD/$number.stderr"
    outcome=$?
    set -e
    printf '%s\\n' "$outcome" > "$RECORD/$number.status"
    if [ "$outcome" -ne 0 ]; then exit "$outcome"; fi
}
'''
    driver += '\n'.join(f'record_cell {number:02} {shlex.quote(command)}'
                        for number, command in enumerate(COMMANDS, 1))
    result = subprocess.run([shell, '-c', driver], cwd=software,
                            env=env, text=True, capture_output=True, timeout=900)
    observations = []
    for number, command in enumerate(COMMANDS, 1):
        prefix = cells / f'{number:02}'
        if not prefix.with_suffix('.status').exists():
            break
        observations.append({'number': number, 'command': command,
                             'exit_code': int(prefix.with_suffix('.status').read_text()),
                             'stdout': prefix.with_suffix('.stdout').read_text(),
                             'stderr': prefix.with_suffix('.stderr').read_text()})
    os_release = Path('/etc/os-release').read_text()
    architecture = platform.machine()
    receipt = {
        'schema': 'guavajam.workflow-exercise.v1',
        'workflow': 'Browser search setup',
        'software': {'revision': revision, 'tree': tree},
        'fixture_sha256': sha256(Path(__file__)),
        'fixture_execution': 'Fixed trusted commands; documentation is never executed.',
        'environment': compatibility(os_release, architecture),
        'raw_environment': {'os_release': os_release, 'architecture': architecture, 'versions': versions},
        'starting_state': {'node_modules_present': False, 'selected_mise_node_present': False,
                           'runtime_files': json.loads(before),
                           'base_tools': 'Previously installed pinned tools linked into a new mise state.'},
        'preparation': preparation, 'cells': observations,
        'driver_exit_code': result.returncode,
        'driver_stdout': result.stdout, 'driver_stderr': result.stderr,
        'workflows': {'guide-search.md': {'steps': [
            {'anchor': anchor, **cell} for anchor, cell in zip(ANCHORS, observations)
        ], 'checks': []}},
    }
    (output / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    if result.returncode or len(observations) != len(COMMANDS):
        raise RuntimeError('Search setup failed; see receipt.json')
    env['MISE_DISABLE_TOOLS'] = ''
    env['GUAVAJAM_SQLITE_WASM_DIR'] = str(software / 'node_modules/@sqlite.org/sqlite-wasm/dist')
    env['GUAVAJAM_REQUIRE_SEARCH'] = '1'
    for name in ('node', 'npm'):
        versions[name] = run([str(mise), 'exec', '--', name, '--version'], cwd=software, env=env)
    native = '''import hashlib, json, os
from pathlib import Path
from a_guavajam_static_website_generator.search_index import _runtime_files
from guavajam.catalog import CatalogError
files = _runtime_files()
result = {'runtime_asset_count': len(files), 'files': {
    name: {'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'bytes': path.stat().st_size}
    for name, path in files.items()}}
os.environ['GUAVAJAM_SQLITE_WASM_DIR'] = str(Path(os.environ['GUAVAJAM_SQLITE_WASM_DIR']) / 'missing')
try:
    _runtime_files()
except CatalogError as exc:
    result['missing_runtime_failure'] = str(exc)
else:
    raise AssertionError('Missing explicitly required runtime did not fail')
print(json.dumps(result))
'''
    receipt['native_runtime'] = json.loads(run([str(python), '-c', native], cwd=software, env=env))
    receipt['source_status_after'] = run(['git', 'status', '--porcelain=v1'], cwd=software, env=env)
    if receipt['source_status_after']:
        raise ValueError('Tracked software source changed during the workflow')
    native = receipt['native_runtime']
    if not native['runtime_asset_count'] or not native.get('missing_runtime_failure'):
        raise ValueError('Runtime selection and required-runtime failure must both be exercised')
    receipt['workflows']['guide-search.md']['checks'] = [
        {'name': 'commands completed', 'passed': True,
         'observation': f'All {len(observations)} fixed commands returned exit code 0.'},
        {'name': 'runtime selection', 'passed': True,
         'observation': f'No runtime files before setup; {native["runtime_asset_count"]} files selected afterward.'},
        {'name': 'missing runtime rejected', 'passed': True,
         'observation': native['missing_runtime_failure']},
        {'name': 'software unchanged', 'passed': True,
         'observation': 'git status --porcelain=v1 was empty before and after the workflow.'},
    ]
    receipt['passed'] = True
    (output / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--software', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        receipt = record(args.software, args.output)
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1)
    print(json.dumps({'passed': receipt['passed'], 'source_revision': receipt['software']['revision'],
                      'commands': len(receipt['cells']),
                      'runtime_assets': receipt['native_runtime']['runtime_asset_count']}))
