"""Record independently owned workflow cells without executing documentation."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shlex
import subprocess


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def command(*args, cwd=None, env=None):
    result = subprocess.run(args, cwd=cwd, env=env, text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError(f'{args[0]} failed ({result.returncode}): {result.stderr[-8192:]}')
    return result.stdout.strip()


def environment_details():
    result = {'os': dict(line.split('=', 1) for line in Path('/etc/os-release').read_text().splitlines()
                         if '=' in line), 'architecture': platform.machine(),
              'python': platform.python_version(), 'shell': command('bash', '--version').splitlines()[0],
              'git': command('git', '--version'), 'pandoc': command('pandoc', '--version').splitlines()[0]}
    result['os'] = {key: value.strip('"') for key, value in result['os'].items()}
    return result


def environment():
    details = environment_details()
    return {'os': details['os']['ID'] + ' ' + details['os']['VERSION_ID'],
            'architecture': {'x86_64': 'x86-64', 'aarch64': 'arm64'}.get(details['architecture'], details['architecture']),
            'shell': 'bash'}


def software(root):
    if command('git', 'status', '--porcelain=v1', '--untracked-files=normal', cwd=root):
        raise ValueError('Workflow evidence requires an exact clean software checkout')
    return {'revision': command('git', 'rev-parse', 'HEAD', cwd=root),
            'tree': command('git', 'rev-parse', 'HEAD^{tree}', cwd=root)}


def save(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')


def session(cells, directory, *, cwd, env=None, inputs=None, state_names=(), expected_status=None):
    """One Bash process; files retain complete streams even when a cell fails."""
    directory.mkdir(parents=True)
    inputs = inputs or {}
    expected_status = expected_status or {}
    if any(type(code) is not int or not 0 <= code <= 255 for code in expected_status.values()):
        raise ValueError('expected exit codes must be integers from 0 through 255')
    if any(not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', name) for name in state_names):
        raise ValueError('state_names must be Bash variable names')
    script = ['set -Euo pipefail', "trap 'workflow_status=$?; printf \"%s\\n\" \"$workflow_status\" > \"$workflow_cell.status\"; if [ \"$workflow_status\" -ne \"$workflow_expected\" ]; then exit \"$workflow_status\"; fi' ERR"]
    for number, (name, source) in enumerate(cells, 1):
        stem = directory / f'{number:02d}-{name}'
        stem.with_suffix('.sh').write_text(source + '\n')
        stem.with_suffix('.stdin').write_text(inputs.get(name, ''))
        script += [f'workflow_cell={shlex.quote(str(stem))}',
                   f'workflow_expected={expected_status.get(name, 0)}',
                   f'. {shlex.quote(str(stem.with_suffix(".sh")))} '
                   f'< {shlex.quote(str(stem.with_suffix(".stdin")))} '
                   f'> {shlex.quote(str(stem.with_suffix(".stdout")))} '
                   f'2> {shlex.quote(str(stem.with_suffix(".stderr")))}',
                   'workflow_status=$?',
                   'printf "%s\\n" "$workflow_status" > "$workflow_cell.status"',
                   'if [ "$workflow_status" -ne "$workflow_expected" ]; then exit 1; fi']
    if state_names:
        script.append("printf '%s\\0' " + ' '.join('"${' + name + '-}"' for name in state_names)
                      + ' > ' + shlex.quote(str(directory / 'state.bin')))
    driver = directory / 'session.sh'
    driver.write_text('\n'.join(script) + '\n')
    result = subprocess.run(['bash', '--noprofile', '--norc', str(driver)], cwd=cwd, env=env,
                            text=True, capture_output=True)
    rows = []
    for number, (name, source) in enumerate(cells, 1):
        stem = directory / f'{number:02d}-{name}'
        def read(suffix):
            path = stem.with_suffix(suffix)
            return path.read_text() if path.exists() else None
        status = read('.status')
        rows.append({'anchor': name, 'command': source, 'exit_code': int(status) if status else None,
                     'expected_exit_code': expected_status.get(name, 0),
                     'stdout': read('.stdout'), 'stderr': read('.stderr')})
    state_path = directory / 'state.bin'
    state = dict(zip(state_names, state_path.read_bytes().decode().split('\0')[:-1])) if state_path.exists() else {}
    return {'steps': rows, 'exit_code': result.returncode, 'stdout': result.stdout,
            'stderr': result.stderr, 'state': state,
            'recorded_at': datetime.now(timezone.utc).isoformat()}
