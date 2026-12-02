"""Qualify exact software/documentation and prepare immutable artifact evidence; never release."""
from pathlib import Path
import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from workspace import ROOT, PROJECTS, PYTHON_PROJECTS, ARCHIVER_NAME, DEPENDENCIES, MODULES
from version import check
from documentation_qualification import qualify_documentation, software_identity, run, verification_environment, CommandFailure
from documentation_reference import verified_tools, encoded

SCHEMA = 'guavajam.prepared-artifacts.v1'


def output_path(path):
    path = Path(path).expanduser().absolute()
    if path.exists() or path.is_symlink() or path.resolve() != path or path.is_relative_to(ROOT):
        raise ValueError('output must be a new external directory without symlink ancestors')
    return path


def build_artifacts(selected, version):
    env = verification_environment()
    python = [name for name in selected if name in PYTHON_PROJECTS]
    build = set(python)
    for name in python:
        build.update(DEPENDENCIES[name])
    for name in sorted(build):
        run(['uv', 'build', '--package', name], env=env)
    checks = []
    for name in python:
        run([sys.executable, str(ROOT / 'tools/check_artifacts.py'), '--package', name], timeout=1200, env=env)
        checks.append({'package': name, 'check': 'isolated-wheel-sdist-and-native-tests', 'exit_code': 0})
    if ARCHIVER_NAME in selected:
        project = PROJECTS[ARCHIVER_NAME]
        run(['node', '--test', 'tests/test_chatgpt_capture.mjs'], cwd=project, env=env)
        run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_*.py'], cwd=project, env=env)
        run([sys.executable, str(project / 'tools/build.py'), '--output',
             str(ROOT / 'dist' / (ARCHIVER_NAME + '-' + version + '.zip'))], env=env)
        checks.append({'package': ARCHIVER_NAME, 'check': 'native-capture-and-reproducible-zip', 'exit_code': 0})
    artifacts = {}
    for name in selected:
        stem = MODULES[name] if name in PYTHON_PROJECTS else name
        suffixes = ['-py3-none-any.whl', '.tar.gz'] if name in PYTHON_PROJECTS else ['.zip']
        for suffix in suffixes:
            path = ROOT / 'dist' / (stem + '-' + version + suffix)
            if not path.is_file() or path.is_symlink():
                raise ValueError('missing or unsafe selected artifact')
            artifacts[path] = name
    return artifacts, checks


def prepare(*, package, version, output, software_revision, documentation_repo=ROOT,
            documentation_edition=None, documentation_allowed_signers=None,
            documentation_previous_catalog=None, documentation_review=''):
    output = output_path(output)
    selected = list(PROJECTS) if package == 'all' else [package]
    identity = software_identity(software_revision)
    tools = verified_tools()
    if check() != version:
        raise ValueError('requested version differs from committed metadata')
    needs_core = any(name == 'guavajam' or 'guavajam' in DEPENDENCIES[name] for name in selected)
    if needs_core and (not documentation_edition or not documentation_allowed_signers):
        raise ValueError('core and its consumers require an exact accepted documentation edition and external trust')
    documentation = None
    if needs_core:
        documentation = qualify_documentation(software_revision, documentation_repo, documentation_edition,
            documentation_allowed_signers, previous=documentation_previous_catalog, review=documentation_review)
    elif documentation_edition or documentation_allowed_signers or documentation_previous_catalog or documentation_review:
        raise ValueError('the independent browser archiver has no core documentation association')
    artifacts, checks = build_artifacts(selected, version)
    if software_identity(software_revision) != identity:
        raise ValueError('software source changed during artifact qualification')
    output.parent.mkdir(parents=True, exist_ok=True)
    # Keep incomplete builds private; publish the complete directory in one rename.
    # A sibling exclusive claim serializes preparations for the same destination.
    claim = output.with_name(output.name + '.preparing')
    descriptor = os.open(claim, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        os.close(descriptor)
        output_path(output)
        with tempfile.TemporaryDirectory(prefix='.guavajam-prepared-', dir=output.parent) as directory:
            staging = Path(directory) / 'artifacts'
            staging.mkdir()
            records = {}
            for path, owner in artifacts.items():
                destination = staging / path.name
                shutil.copyfile(path, destination)
                records[path.name] = {'package': owner, 'sha256': hashlib.sha256(destination.read_bytes()).hexdigest()}
            evidence = {'schema': SCHEMA, 'version': version, 'packages': selected,
                        'software': identity, 'verified_tools': tools, 'documentation': documentation,
                        'artifact_checks': checks, 'artifacts': records}
            (staging / 'EVIDENCE.json').write_bytes(encoded(evidence))
            sums = [hashlib.sha256(p.read_bytes()).hexdigest() + '  ' + p.name for p in sorted(staging.iterdir())]
            (staging / 'SHA256SUMS').write_text('\n'.join(sums) + '\n')
            output_path(output)
            staging.rename(output)
        return evidence
    finally:
        claim.unlink()


def argument_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', choices=['all', *PROJECTS], default='all')
    parser.add_argument('--version', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--software-revision', required=True, help='Exact clean trusted software commit')
    parser.add_argument('--documentation-repo', type=Path, default=ROOT)
    parser.add_argument('--documentation-edition', help='Exact accepted edition on refs/heads/guavajam')
    parser.add_argument('--documentation-allowed-signers', type=Path, help='External operator SSH publisher policy')
    parser.add_argument('--documentation-previous-catalog', type=Path)
    parser.add_argument('--documentation-review', default='', help='Applicability rationale when software trees differ')
    return parser


def main(argv=None):
    parser = argument_parser()
    args = parser.parse_args(argv)
    try:
        prepare(**vars(args))
    except CommandFailure as exc:
        parser.exit(1, 'Artifact preparation failed: ' + str(exc) + '\n')
    except (ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError):
        # Native diagnostics can contain private paths, source text or URLs. Keep this boundary controlled.
        parser.exit(1, 'Artifact preparation failed; verify exact identities, accepted history, native checks and output custody.\n')
    print('Selected artifacts and exact documentation evidence prepared; no release created')


if __name__ == '__main__':
    main()
