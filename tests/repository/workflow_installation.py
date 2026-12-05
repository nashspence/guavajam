"""Record installation and fresh-session setup in a pinned minimal Ubuntu container."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import uuid

from workflow_session import command, digest, prepare_session, read_session, save, software

ROOT = Path(__file__).resolve().parents[2]
IMAGE = 'ubuntu@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391'
PLATFORM = 'linux/amd64'

INSTALL = (
    ('preflight-1', 'cat /etc/os-release'),
    ('preflight-2', 'uname -m'),
    ('apt-update', 'sudo apt-get update'),
    ('ca-install', 'sudo apt-get install --yes --no-install-recommends ca-certificates'),
    ('git-install', 'sudo apt-get install --yes --no-install-recommends git'),
    ('git-check', 'git --version'),
    ('choose-code', "printf '%s' 'Exact reviewed software commit SHA: ' >&2\nIFS= read -r CODE"),
    ('setup-directory-1', 'umask 077'),
    ('setup-directory-2', 'SETUP=$(mktemp -d "$HOME/guavajam-setup.XXXXXX")'),
    ('setup-directory-3', 'printf \'%s\\n\' "$SETUP"'),
    ('clone-code-1', 'SOFTWARE="$SETUP/guavajam"'),
    ('clone-code-2', 'git clone https://github.com/nashspence/guavajam.git "$SOFTWARE"'),
    ('checkout-code-1', 'cd "$SOFTWARE"'),
    ('checkout-code-2', 'git fetch --no-tags origin "$CODE"\ngit checkout --detach "$CODE"'),
    ('check-code', 'git rev-parse HEAD'),
    ('read-pins', 'cat mise.toml'),
    ('curl-install', 'sudo apt-get install --yes --no-install-recommends curl'),
    ('curl-check', 'curl --version'),
    ('minisign-install', 'sudo apt-get install --yes --no-install-recommends minisign'),
    ('minisign-check', 'minisign -v'),
    ('mise-location-1', 'mkdir "$SETUP/download" "$SETUP/bin"'),
    ('mise-location-2', 'cd "$SETUP/download"'),
    ('mise-location-3', 'MISE_RELEASE=https://github.com/jdx/mise/releases/download/v2026.11.0'),
    ('mise-location-4', 'MISE_ASSET=mise-v2026.11.0-linux-x64'),
    ('mise-download-1', 'curl --fail --location --remote-name "$MISE_RELEASE/$MISE_ASSET"'),
    ('mise-download-2', 'curl --fail --location --remote-name "$MISE_RELEASE/SHASUMS256.txt"'),
    ('mise-download-3', 'curl --fail --location --remote-name "$MISE_RELEASE/SHASUMS256.txt.minisig"'),
    ('mise-signature', 'minisign -Vm SHASUMS256.txt \\\n  -P RWTC3g8W3z4RZK3V3qv7fa1QY4JEWyBtqIHW+85QlJpZc5yG+uNYNBSZ'),
    ('mise-checksum', 'sha256sum --check --ignore-missing SHASUMS256.txt'),
    ('mise-install-1', 'install -m 0755 "$MISE_ASSET" "$SETUP/bin/mise"'),
    ('mise-install-2', 'export PATH="$SETUP/bin:$PATH"'),
    ('mise-version-1', 'command -v mise'),
    ('mise-version-2', 'mise --version'),
    ('mise-state-1', 'export MISE_DATA_DIR="$SETUP/mise/data"'),
    ('mise-state-2', 'export MISE_CONFIG_DIR="$SETUP/mise/config"'),
    ('mise-state-3', 'export MISE_CACHE_DIR="$SETUP/mise/cache"'),
    ('mise-state-4', 'export MISE_STATE_DIR="$SETUP/mise/state"'),
    ('trust-config-1', 'cd "$SOFTWARE"'),
    ('trust-config-2', 'mise trust'),
    ('trust-config-3', 'export MISE_DISABLE_TOOLS=node'),
    ('python-install', 'mise install python'),
    ('python-where', 'mise where python'),
    ('uv-install', 'mise install uv'),
    ('uv-where', 'mise where uv'),
    ('pandoc-install', 'mise install pandoc'),
    ('pandoc-where', 'mise where pandoc'),
    ('install', 'mise exec -- uv sync --locked --package guavajam --no-dev'),
    ('ssh-install', 'sudo apt-get install --yes --no-install-recommends openssh-client'),
    ('ssh-check', 'command -v ssh-keygen'),
    ('environment-1', 'export CODE SOFTWARE SETUP'),
    ('environment-2', 'export PATH="$SOFTWARE/.venv/bin:$PATH"'),
    ('environment-3', 'mise exec -- /bin/sh /record/installed/session.sh'),
    ('check-guavajam-1', 'python --version'),
    ('check-guavajam-2', 'uv --version'),
    ('check-guavajam-3', 'pandoc --version'),
    ('check-guavajam-4', 'command -v guavajam'),
    ('check-guavajam-5', 'guavajam --help'),
)

RESUME = (
    ('resume-input-1', "printf '%s' 'Existing setup directory (absolute path): ' >&2\nIFS= read -r SETUP"),
    ('resume-input-2', "printf '%s' 'Exact reviewed software commit SHA: ' >&2\nIFS= read -r CODE"),
    ('resume-input-3', 'SOFTWARE="$SETUP/guavajam"'),
    ('resume-input-4', 'cd "$SOFTWARE"'),
    ('resume-input-5', 'git rev-parse HEAD'),
    ('resume-env-1', 'export MISE_DATA_DIR="$SETUP/mise/data"'),
    ('resume-env-2', 'export MISE_CONFIG_DIR="$SETUP/mise/config"'),
    ('resume-env-3', 'export MISE_CACHE_DIR="$SETUP/mise/cache"'),
    ('resume-env-4', 'export MISE_STATE_DIR="$SETUP/mise/state"'),
    ('resume-env-5', 'export MISE_DISABLE_TOOLS=node'),
    ('resume-env-6', 'export CODE SOFTWARE SETUP'),
    ('resume-env-7', 'export PATH="$SETUP/bin:$SOFTWARE/.venv/bin:$PATH"'),
    ('resume-env-8', 'mise exec -- /bin/sh /record/optional/session.sh'),
)

OPTIONAL = (
    ('optional-cwd', 'cd "$SOFTWARE"'),
    ('generator-command', 'mise exec -- uv sync --locked --package guavajam \\\n  --package a-guavajam-static-website-generator --no-dev'),
    ('generator-check-1', 'command -v a-guavajam-static-website-generator'),
    ('generator-check-2', 'a-guavajam-static-website-generator site --help'),
    ('extractor-command', 'mise exec -- uv sync --locked --package guavajam \\\n  --package a-chatgpt-conversation-archive-gfm-extractor --no-dev'),
    ('extractor-check-1', 'command -v a-chatgpt-conversation-archive-gfm-extractor'),
    ('extractor-check-2', 'a-chatgpt-conversation-archive-gfm-extractor --help'),
    ('both-command', 'mise exec -- uv sync --locked --package guavajam \\\n  --package a-guavajam-static-website-generator \\\n  --package a-chatgpt-conversation-archive-gfm-extractor --no-dev'),
    ('both-check-1', 'command -v a-guavajam-static-website-generator'),
    ('both-check-2', 'command -v a-chatgpt-conversation-archive-gfm-extractor'),
)

BOOTSTRAP = r"""#!/bin/sh
set -eu
umask 077
finish() {
    status=$?
    trap - 0
    chown -R "$RECORD_UID:$RECORD_GID" /record
    chmod -R u+rwX /record
    exit "$status"
}
trap finish 0
dpkg-query -W -f='${Package}\t${Version}\n' > /record/base-packages.tsv
cat /etc/os-release > /record/os-release
uname -m > /record/architecture
readlink -f /bin/sh > /record/shell-path
: > /record/absent-tools
for tool in git mise curl minisign uv pandoc ssh-keygen python3 node; do
    if command -v "$tool" >/dev/null 2>&1; then
        printf 'Unexpected installed tool: %s\n' "$tool" >&2
        exit 1
    fi
    printf '%s\n' "$tool" >> /record/absent-tools
done
apt-get update
apt-get install --yes --no-install-recommends sudo
useradd -m -s /bin/sh reader
printf 'reader ALL=(ALL) NOPASSWD: ALL\n' > /etc/sudoers.d/reader
chmod 0440 /etc/sudoers.d/reader
chown -R reader:reader /record
runuser -u reader -- env -i HOME=/home/reader USER=reader LOGNAME=reader \
    PATH=/usr/local/bin:/usr/bin:/bin CODE="$CODE" /bin/sh /record/install/session.sh
runuser -u reader -- env -i HOME=/home/reader USER=reader LOGNAME=reader \
    PATH=/usr/local/bin:/usr/bin:/bin /bin/sh /record/resume/session.sh
dpkg-query -W -f='${Package}\t${Version}\n' > /record/final-packages.tsv
"""

PHASES = {'install': INSTALL[:-5], 'installed': INSTALL[-5:],
          'resume': RESUME, 'optional': OPTIONAL}
STATE_NAMES = ('SETUP', 'SOFTWARE', 'CODE')


def prepare(output, revision):
    """Prepare only software-owned cells, before any container command is run."""
    if not re.fullmatch('[0-9a-f]{40}', revision):
        raise ValueError('Choose a full software revision')
    output.mkdir(parents=True)
    fixture = output / 'fixture'
    fixture.mkdir()
    records = output / 'records'
    for name, cells in PHASES.items():
        driver = prepare_session(cells, records / name,
            execution_directory=Path('/record') / name,
            inputs={'choose-code': revision + '\n'} if name == 'install' else {},
            state_names=STATE_NAMES if name in {'install', 'resume'} else ())
        if name == 'install':
            with driver.open('a') as stream:
                stream.write('\ntest "$(git -C "$SOFTWARE" rev-parse HEAD)" = "$CODE"\nprintf \'%s\\n\' "$SETUP" > /record/resume/01-resume-input-1.stdin\nprintf \'%s\\n\' "$CODE" > /record/resume/02-resume-input-2.stdin\n')
        if name == 'resume':
            with driver.open('a') as stream:
                stream.write('test "$(git -C "$SOFTWARE" rev-parse HEAD)" = "$CODE"\n')
    (fixture / 'container.sh').write_text(BOOTSTRAP)
    fixture.chmod(0o755)
    (fixture / 'container.sh').chmod(0o644)
    return fixture, records


def record(output):
    identity = software(ROOT)
    fixture, records = prepare(output, identity['revision'])
    name = 'guavajam-installation-' + uuid.uuid4().hex[:12]
    started = False
    try:
        subprocess.run(['docker', 'pull', '--platform', PLATFORM, IMAGE], check=True,
                       capture_output=True, text=True, timeout=600)
        image = json.loads(command('docker', 'image', 'inspect', IMAGE))[0]
        selected_image = {key: image[key] for key in ('Id', 'RepoDigests', 'Size', 'Architecture', 'Os')}
        save(output / 'image.json', selected_image)
        args = ['docker', 'run', '--name', name, '--platform', PLATFORM,
                '--memory', '3g', '--cpus', '2', '--pids-limit', '256',
                '--env', 'CODE=' + identity['revision'], '--env', 'RECORD_UID=' + str(os.getuid()),
                '--env', 'RECORD_GID=' + str(os.getgid()),
                '--mount', 'type=bind,src=' + str(fixture) + ',dst=/review,readonly',
                '--mount', 'type=bind,src=' + str(records) + ',dst=/record',
                IMAGE, '/bin/sh', '/review/container.sh']
        started = True
        container = subprocess.run(args, capture_output=True, text=True, timeout=1800)
        (output / 'container.stdout').write_text(container.stdout)
        (output / 'container.stderr').write_text(container.stderr)
        phases = {phase: read_session(cells, records / phase, container.returncode,
                    state_names=STATE_NAMES if phase in {'install', 'resume'} else ())
                  for phase, cells in PHASES.items()}
        for phase, result in phases.items():
            save(records / phase / 'session.json', result)
        if container.returncode or any(value['exit_code'] for value in phases.values()):
            raise RuntimeError('Installation recording failed; inspect retained statuses and streams')
        state = phases['install']['state']
        assert phases['resume']['state'] == state and state['CODE'] == identity['revision']
        system = dict(line.split('=', 1) for line in (records / 'os-release').read_text().splitlines() if '=' in line)
        system = {key: value.strip('"') for key, value in system.items()}
        shell = (records / 'shell-path').read_text().strip()
        environment = {'os': system['ID'] + ' ' + system['VERSION_ID'],
                       'architecture': {'x86_64': 'x86-64'}.get((records / 'architecture').read_text().strip(),
                                                             (records / 'architecture').read_text().strip()),
                       'shell': Path(shell).name}
        starting = {'image': IMAGE, 'platform': PLATFORM, 'image_identity': selected_image,
                    'os_release': system, 'shell_path': shell,
                    'initially_absent': (records / 'absent-tools').read_text().splitlines(),
                    'bootstrap': 'Only sudo and a disposable non-root user were added before the recorded cells.',
                    'base_packages': (records / 'base-packages.tsv').read_text().splitlines(),
                    'final_packages': (records / 'final-packages.tsv').read_text().splitlines()}
        workflows = {}
        for document, steps in [
                ('guide-install.md', phases['install']['steps'] + phases['installed']['steps']),
                ('guide-resume.md', phases['resume']['steps']),
                ('guide-tools.md', phases['optional']['steps'])]:
            workflows[document] = {'steps': steps, 'checks': [
                {'name': 'all command cells completed', 'passed': True,
                 'observation': {'steps': len(steps), 'exit_code': 0}},
                {'name': 'exact reviewed software retained', 'passed': True,
                 'observation': identity},
                {'name': 'actual script-backed shell transitions', 'passed': True,
                 'observation': 'The recorder launched noninteractive system sh scripts; no interactive prompt turn was observed.'}]}
        receipt = {'schema': 'guavajam.workflow-exercise.v1', 'passed': True,
                   'software': identity, 'environment': environment, 'starting_state': starting,
                   'fixture_sha256': digest(Path(__file__)),
                   'session_recorder_sha256': digest(ROOT / 'tests/repository/workflow_session.py'),
                   'workflows': workflows, 'state': state,
                   'transitions': {'installed': dict(INSTALL)['environment-3'],
                                   'optional': dict(RESUME)['resume-env-8']}}
        save(output / 'receipt.json', receipt)
        return receipt
    except subprocess.TimeoutExpired as exc:
        for stream in ('stdout', 'stderr'):
            value = getattr(exc, stream, None)
            if value is not None:
                (output / ('container.' + stream)).write_bytes(value.encode() if isinstance(value, str) else value)
        save(output / 'failure.json', {'passed': False, 'phase': 'timeout'})
        raise
    finally:
        subprocess.run(['docker', 'rm', '-f', name], capture_output=True, timeout=30)
        if started:
            # Restore ownership even if a timeout prevented the in-container exit trap.
            subprocess.run(['docker', 'run', '--rm', '--network', 'none', '--entrypoint', '/bin/sh',
                '--mount', 'type=bind,src=' + str(records) + ',dst=/record', IMAGE,
                '-c', 'chown -R "$1:$2" /record && chmod -R u+rwX /record',
                'sh', str(os.getuid()), str(os.getgid())], check=True, capture_output=True, timeout=60)



if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = record(args.output.resolve())
    print(json.dumps({'passed': result['passed'], 'software': result['software'],
                      'steps': {name: len(value['steps']) for name, value in result['workflows'].items()}}))
