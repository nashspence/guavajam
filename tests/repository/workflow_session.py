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


def posix_shell():
    """Use the system sh rather than an assumed login shell or a PATH alias."""
    Path('/bin/sh').resolve(strict=True)
    return '/bin/sh'


def environment_details():
    result = {'os': dict(line.split('=', 1) for line in Path('/etc/os-release').read_text().splitlines()
                         if '=' in line), 'architecture': platform.machine(),
              'python': platform.python_version(), 'shell': Path(posix_shell()).resolve().name,
              'shell_path': str(Path(posix_shell()).resolve()),
              'git': command('git', '--version'), 'pandoc': command('pandoc', '--version').splitlines()[0]}
    result['os'] = {key: value.strip('"') for key, value in result['os'].items()}
    return result


def environment():
    details = environment_details()
    return {'os': details['os']['ID'] + ' ' + details['os']['VERSION_ID'],
            'architecture': {'x86_64': 'x86-64', 'aarch64': 'arm64'}.get(details['architecture'], details['architecture']),
            'shell': details['shell']}


def software(root):
    if command('git', 'status', '--porcelain=v1', '--untracked-files=normal', cwd=root):
        raise ValueError('Workflow evidence requires an exact clean software checkout')
    return {'revision': command('git', 'rev-parse', 'HEAD', cwd=root),
            'tree': command('git', 'rev-parse', 'HEAD^{tree}', cwd=root)}


def save(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')


def prepare_session(cells, directory, *, inputs=None, state_names=(), expected_status=None, execution_directory=None):
    """Write the shared recorder for either a local or isolated execution path."""
    directory.mkdir(parents=True)
    execution_directory = Path(execution_directory) if execution_directory is not None else directory
    inputs = inputs or {}
    expected_status = expected_status or {}
    if any(type(code) is not int or not 0 <= code <= 255 for code in expected_status.values()):
        raise ValueError('expected exit codes must be integers from 0 through 255')
    if any(not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', name) for name in state_names):
        raise ValueError('state_names must be POSIX shell variable names')
    # Source successful cells in the same shell. An if-condition around the
    # source operation would suppress errexit and could hide an earlier failure.
    script = ['set -eu', 'workflow_active=', '''record_exit() {
    workflow_status=$?
    trap - 0
    if [ -n "$workflow_active" ]; then
        printf '%s\\n' "$workflow_status" > "$workflow_active.status"
    fi
    exit "$workflow_status"
}''', 'trap record_exit 0']
    for number, (name, source) in enumerate(cells, 1):
        stem = directory / f'{number:02d}-{name}'
        stem.with_suffix('.sh').write_text(source + '\n')
        stem.with_suffix('.stdin').write_text(inputs.get(name, ''))
        target = execution_directory / stem.name
        invocation = (f'. {shlex.quote(str(target.with_suffix(".sh")))} '
                      f'< {shlex.quote(str(target.with_suffix(".stdin")))} '
                      f'> {shlex.quote(str(target.with_suffix(".stdout")))} '
                      f'2> {shlex.quote(str(target.with_suffix(".stderr")))}')
        expected = expected_status.get(name, 0)
        script.append(f'workflow_active={shlex.quote(str(target))}')
        if expected:
            # A failing cell runs in an isolated subshell with errexit enabled.
            # Its filesystem effects remain; its shell state is not retained.
            # The only current expected failure is the single-command rollback.
            script.extend(['set +e', '(set -e; ' + invocation + ')',
                           'workflow_status=$?', 'set -e'])
        else:
            script.extend([invocation, 'workflow_status=$?'])
        script.extend(['printf "%s\\n" "$workflow_status" > "$workflow_active.status"',
                       'workflow_active=',
                       f'test "$workflow_status" -eq {expected}'])
    if state_names:
        script.append("printf '%s\\0' " + ' '.join('"${' + name + '-}"' for name in state_names)
                      + ' > ' + shlex.quote(str(execution_directory / 'state.bin')))
    driver = directory / 'session.sh'
    driver.write_text('\n'.join(script) + '\n')
    return driver


def session(cells, directory, *, cwd, env=None, inputs=None, state_names=(), expected_status=None):
    """Run one prepared POSIX shell, preserving state and complete cell receipts."""
    driver = prepare_session(cells, directory, inputs=inputs, state_names=state_names,
                             expected_status=expected_status)
    process_env = dict(os.environ if env is None else env)
    for startup in ('ENV', 'BASH_ENV'):
        process_env.pop(startup, None)
    result = subprocess.run([posix_shell(), str(driver)], cwd=cwd, env=process_env,
                            text=True, capture_output=True)
    return read_session(cells, directory, result.returncode, stdout=result.stdout,
                        stderr=result.stderr, state_names=state_names, expected_status=expected_status)


def read_session(cells, directory, exit_code, *, stdout='', stderr='', state_names=(), expected_status=None):
    """Check the same complete receipt contract after local or container execution."""
    expected_status = expected_status or {}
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
    complete = all(row['exit_code'] == row['expected_exit_code']
                   and row['stdout'] is not None and row['stderr'] is not None for row in rows)
    complete = complete and (not state_names or state_path.exists())
    return {'steps': rows, 'exit_code': exit_code or (0 if complete else 1), 'stdout': stdout,
            'stderr': stderr, 'state': state,
            'recorded_at': datetime.now(timezone.utc).isoformat()}
