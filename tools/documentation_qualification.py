"""Trusted developer qualification of one exact accepted public-surface documentation edition."""
from pathlib import Path
import os
import re
import subprocess
import sys

from workspace import ROOT
import documentation_reference as reference
from guavajam.catalog import read_catalog
from guavajam.publication_protocol import discover, oid
from guavajam.publication_ref import PUBLICATION_REF
from guavajam.source_snapshot import snapshot


class CommandFailure(ValueError):
    """A bounded diagnostic without native output, source text, URLs or private paths."""
    def __init__(self, args, result):
        scripts = {'documentation_reference.py', 'run_tests.py', 'check_artifacts.py', 'build.py'}
        label = next((Path(a).name for a in args if Path(a).name in scripts), Path(args[0]).name)
        names = sorted(set(re.findall(r'(?:ERROR|FAIL): (test_[a-z_]{1,100}|setUpClass)\b', result.stdout + result.stderr)))[:5]
        allowed = {p.name for p in (ROOT / 'tools').glob('*.py')}
        frames = [(name, line) for name, line in re.findall(
            r'File "[^"]*/([a-z_]+\.py)", line ([0-9]+)', result.stdout + result.stderr) if name in allowed][-5:]
        super().__init__('native check ' + label + ' failed (exit ' + str(result.returncode) +
                         ('; tests: ' + ', '.join(names) if names else '') + ')' +
                         ('; stages: ' + ', '.join(name + ':' + line for name, line in frames) if frames else ''))


def run(args, *, cwd=ROOT, timeout=300, env=None):
    result = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        raise CommandFailure(args, result)
    return result.stdout.strip()


def verification_environment():
    # No publication/provider authority is needed by trusted generation or native tests.
    prefixes = ('S3_', 'AWS_', 'BACKBLAZE_', 'CLOUDFLARE_', 'GUAVAJAM_PUBLISHER_', 'GH_', 'GITHUB_', 'PIP_', 'UV_')
    env = {k: v for k, v in os.environ.items() if not k.startswith(prefixes)
           and k not in {'PYTHONPATH', 'PYTHONHOME', 'VIRTUAL_ENV'}}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull,
               GIT_TERMINAL_PROMPT='0', UV_NO_PROGRESS='1')
    return env


def software_identity(revision):
    oid(revision)
    selected = reference.source_identity(ROOT)
    if selected['revision'] != revision:
        raise ValueError('selected software differs from the exact clean checkout')
    return selected


def inspect_documentation(software_revision, repo, edition, allowed_signers, *, previous=None):
    selected = software_identity(software_revision)
    tools = reference.verified_tools()
    repo = Path(repo).expanduser().resolve(strict=True)
    if repo == ROOT.resolve() or repo.is_relative_to(ROOT.resolve()) or ROOT.resolve().is_relative_to(repo):
        raise ValueError('documentation must be a separate standalone work repository')
    common = Path(run(['git', 'rev-parse', '--path-format=absolute', '--git-common-dir'], cwd=repo)).resolve(strict=True)
    software_common = Path(run(['git', 'rev-parse', '--path-format=absolute', '--git-common-dir'])).resolve(strict=True)
    if common == software_common:
        raise ValueError('documentation must be a separate standalone work repository')
    policy = Path(allowed_signers).expanduser().resolve(strict=True)
    if not policy.is_file() or policy.is_relative_to(repo):
        raise ValueError('documentation trust must be an external operator policy')
    oid(edition)
    retained = read_catalog(previous) if previous else None
    catalog, _ = discover(repo, ref=PUBLICATION_REF, previous=retained, allowed_signers=policy)
    if edition not in {item['revision'] for item in catalog['editions']}:
        raise ValueError('documentation revision is not an accepted edition')
    with snapshot(repo, edition) as (source, files):
        manifest = reference.check_work(source)
    if software_identity(software_revision) != selected:
        raise ValueError('software source changed during documentation qualification')
    return {'edition': edition, 'accepted_tip': catalog['tip'], 'publication_ref': PUBLICATION_REF,
            'content_tree': next(e['tree'] for e in catalog['editions'] if e['revision'] == edition),
            'scope': reference.SCOPE, 'components': sorted(manifest['facts']['distributions']), 'origin': manifest['origin'],
            'software': selected,
            'generated_files': manifest['files'], 'verified_tools': tools}


def native_behavior():
    checks = [('guavajam', ['tools/run_tests.py', 'guavajam']),
              ('documentation-reference', ['-m', 'unittest', 'discover', '-s', 'tests/repository',
                                            '-p', 'test_documentation_reference.py'])]
    evidence = []
    env = verification_environment()
    env['PYTHONPATH'] = str(ROOT / 'src')
    for name, args in checks:
        run([sys.executable, *args], timeout=1200, env=env)
        evidence.append({'name': name, 'command': ['python', *args], 'exit_code': 0})
    return evidence


def qualify_documentation(software_revision, repo, edition, allowed_signers, *, previous=None):
    selected = software_identity(software_revision)
    evidence = inspect_documentation(software_revision, repo, edition, allowed_signers,
                                     previous=previous)
    evidence['native_behavior'] = native_behavior()
    if software_identity(software_revision) != selected:
        raise ValueError('software source changed during native behavior checks')
    return evidence
