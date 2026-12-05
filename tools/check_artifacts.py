"""Check build boundaries with clean environments outside the source checkout."""
from pathlib import Path
import argparse
from email.parser import BytesParser
import hashlib
import json
import os
import subprocess
import sys
import tarfile
import tempfile
import zipfile
import tomllib
from native_test_evidence import write_bundle,require_execution,source_inputs,hash_inputs
from guavajam.contracts.encoding import PROFILE as ENCODING,canonical,decode,digest
from release_contract.artifacts import read_artifact
from release_contract.evidence import MATRIX_SCHEMA
from version import check
from workspace import PROJECTS, PYTHON_PROJECTS, MODULES, TESTS, GENERATOR_NAME, EXTRACTOR_NAME, ARCHIVER_NAME

ROOT = Path(__file__).resolve().parents[1]
DISTRIBUTIONS = MODULES

def license_files(package):
    project = PROJECTS[package]
    return tomllib.loads((project / 'pyproject.toml').read_text())['project']['license-files']


def legal_source(package, name):
    project = PROJECTS[package]
    return project / name


def run(*args, cwd=None, env=None):
    subprocess.run(args, cwd=cwd, env=env, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package', choices=[*PYTHON_PROJECTS, 'all'], default='all')
    parser.add_argument('--artifacts-dir', type=Path, default=ROOT / 'dist', help='Directory containing the prepared artifacts')
    parser.add_argument('--evidence-output',type=Path,help='New external directory containing the complete matrix and native payload')
    args = parser.parse_args()
    artifacts = args.artifacts_dir
    version = check()
    packages = list(PYTHON_PROJECTS) if args.package == 'all' else [args.package]
    from workspace import CONTRACT_RENDERER_NAME
    env = {key: value for key, value in os.environ.items() if key not in {'PYTHONPATH', 'VIRTUAL_ENV', 'UV_PROJECT_ENVIRONMENT'}}
    env['UV_NO_PROGRESS'] = '1'
    inventory_paths = set()
    for name in packages:
        stem = DISTRIBUTIONS[name]
        inventory_paths.update((artifacts / (stem + '-' + version + '-py3-none-any.whl'),
                                artifacts / (stem + '-' + version + '.tar.gz')))
    inventory_paths.add(artifacts / ('guavajam-' + version + '-py3-none-any.whl'))
    def identities():
        return {p.name:{'component':item.name,'version':item.version,'format':item.format,'sha256':item.sha256}
                for p in sorted(inventory_paths) for item in [read_artifact(p)]}
    inventory = identities()
    tracked = subprocess.check_output(['git','ls-files','-z','--cached'],cwd=ROOT).split(b'\0')
    tool_paths = {name.decode('utf-8') for name in tracked if name and (
        name.startswith((b'tools/',b'release/')) or name in (b'mise.toml',b'uv.lock',b'pyproject.toml'))}
    tool_inputs = hash_inputs(ROOT,tool_paths)
    executions,native_observations,native_payload = {},{},None
    with tempfile.TemporaryDirectory(prefix='guavajam-artifacts-') as directory:
        scratch = Path(directory)
        wheels = {}
        for package in PYTHON_PROJECTS:
            wheel = artifacts / f'{DISTRIBUTIONS[package]}-{version}-py3-none-any.whl'
            if package in packages or package == 'guavajam':
                assert wheel.is_file(), wheel
                wheels[package] = wheel
                with zipfile.ZipFile(wheel) as archive:
                    names = archive.namelist()
                    info = f'{DISTRIBUTIONS[package]}-{version}.dist-info/'
                    metadata = BytesParser().parsebytes(archive.read(info + 'METADATA'))
                    assert metadata['License-Expression'] == 'Apache-2.0', 'wheel license expression differs'
                    assert set(metadata.get_all('License-File', [])) == set(license_files(package))
                    for name in license_files(package):
                        assert archive.read(info + 'licenses/' + name) == legal_source(package, name).read_bytes(), 'wheel lost legal artifact: ' + name
                    assert all(name.startswith((DISTRIBUTIONS[package] + '/', info)) for name in names), 'wheel crossed a package boundary'
                    if package == 'guavajam':
                        schema_name = 'guavajam/contracts/schemas/catalog.schema.json'
                        assert archive.read(schema_name) == (ROOT / 'src' / schema_name).read_bytes(), 'wheel lost native catalog authority'
                        assert not any(name.startswith('a_guavajam_static_website_generator/') for name in names)
                    else:
                        assert not any(name.startswith('guavajam/') for name in names)
                        if package == GENERATOR_NAME:
                            assert any(name.endswith('styles/reading.css') for name in names)
                        elif package == EXTRACTOR_NAME:
                            assert any(name.endswith('/extractor.py') for name in names)
                        assert DISTRIBUTIONS[package] + '/__main__.py' in names
        for package in packages:
            # A standalone sdist must build without the workspace root or sibling sources.
            sdist = artifacts / f'{DISTRIBUTIONS[package]}-{version}.tar.gz'
            with tarfile.open(sdist) as archive:
                assert not any('/some-implementations/' in name or '/tests/' in name for name in archive.getnames()), 'sdist bundled another project or test support'
                for name in license_files(package):
                    legal = archive.extractfile(f'{DISTRIBUTIONS[package]}-{version}/' + name)
                    assert legal is not None and legal.read() == legal_source(package, name).read_bytes(), 'sdist lost legal artifact: ' + name
                archive.extractall(scratch / 'sources', filter='data')
            source = scratch / 'sources' / f'{DISTRIBUTIONS[package]}-{version}'
            run('uv', 'build', '--no-sources', '--wheel', str(source), '--out-dir', str(scratch / 'rebuilt'), env=env)
            rebuilt = scratch / 'rebuilt' / wheels[package].name
            with zipfile.ZipFile(wheels[package]) as original, zipfile.ZipFile(rebuilt) as standalone:
                assert set(original.namelist()) == set(standalone.namelist()), 'sdist lost package files'
                for name in original.namelist():
                    assert original.read(name) == standalone.read(name), 'sdist changed ' + name
            work = scratch / package
            work.mkdir()
            virtual = work / 'environment'
            run('uv', 'venv', '--python', sys.executable, str(virtual), env=env)
            python = virtual / 'bin/python'
            requirements = [str(wheels['guavajam'])] if package == 'guavajam' else [str(wheels['guavajam']), str(wheels[package])]
            run('uv', 'pip', 'install', '--python', str(python), *requirements, env=env)
            # -I removes the checkout and inherited import paths from module resolution.
            run(str(python), '-I', str(ROOT / 'tools/artifact_smoke.py'), package, cwd=work, env=env)
            if package == CONTRACT_RENDERER_NAME:
                with (work / 'CONTRACT-1.json').open('rb') as stream:
                    native_raw=stream.read(16 * 1024 * 1024 + 1)
                native_payload=decode(native_raw,maximum=16 * 1024 * 1024)
                native_observations['guavajam']={
                    'sha256':digest(native_raw),'observer':CONTRACT_RENDERER_NAME,
                    'installed':[wheels['guavajam'].name,wheels[package].name]}
            execution_path = work / 'TEST-EXECUTION.json'
            run(str(python), '-I', str(ROOT / 'tools/run_tests.py'), package,
                '--evidence-output',str(execution_path),cwd=work,env=env)
            execution = json.loads(execution_path.read_bytes())
            # This generic matrix requires every discovered test to have run.
            # Reviewed obligation-to-test associations are checked separately.
            require_execution(execution,required=set(execution['tests']),package=package,version=version)
            installed = [wheels['guavajam'].name] if package == 'guavajam' else [wheels['guavajam'].name,wheels[package].name]
            executions[package] = {'installed':installed,'sdist_content_parity':'passed','installed_smoke':'passed',
                                   'test_execution':execution}
            if package == 'guavajam':
                from release_contract.evidence import catalog_observations
                executions[package]['catalog_observations'] = catalog_observations(execution,version=version)
        if args.package == 'all':
            project = PROJECTS[ARCHIVER_NAME]
            run(sys.executable, str(project / 'tools/build.py'), '--output', str(artifacts / (ARCHIVER_NAME + '-' + version + '.zip')))
        if hash_inputs(ROOT,tool_paths) != tool_inputs:
            raise ValueError('Artifact verification tools changed during conformance')
        if identities() != inventory:
            raise ValueError('Selected prepared artifacts changed during installed conformance')
        matrix = {'schema':MATRIX_SCHEMA,'encoding':ENCODING,
                  'qualification_scope':'isolated-distributions','artifacts':inventory,
                  'artifact_set_sha256':digest(canonical(inventory)),'tool_inputs':tool_inputs,
                  'native_observations':native_observations,'executions':executions}
        from release_contract.evidence import verify_matrix
        verify_matrix(matrix,inventory=inventory,required_components=set(packages),
                      expected_sources={name:source_inputs(ROOT,TESTS[name],[]) for name in packages},expected_tools=tool_inputs,
                      expected_observations=native_observations)
        if args.evidence_output:
            files={'MATRIX.json':matrix}
            if native_payload is not None:
                files['CONTRACT.json']=native_payload
            write_bundle(args.evidence_output,files,source_root=ROOT)
        for artifact in sorted(artifacts.glob('*')):
            if artifact.is_file() and any(artifact.name.startswith(f'{DISTRIBUTIONS[package]}-{version}') for package in packages):
                print(hashlib.sha256(artifact.read_bytes()).hexdigest(), artifact.name)


if __name__ == '__main__':
    main()
