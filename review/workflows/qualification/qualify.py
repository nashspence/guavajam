"""Qualify an inert documentation snapshot against independently regenerated origin files."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--software', type=Path, required=True)
parser.add_argument('--source', type=Path, required=True)
parser.add_argument('--origin', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--expected-software', required=True)
args = parser.parse_args()
software, source, origin, output = (path.resolve() for path in (args.software, args.source, args.origin, args.output))
sys.path[:0] = [str(software / 'tools'), str(software / 'src'), str(software / 'tests/support'),
               str(software / 'some-implementations/a-guavajam-static-website-generator/src')]
import documentation_reference as reference
from guavajam.supporting_metadata import split_frontmatter
from guavajam.source_ast import walk
from guavajam.supporting_gfm import load_gfm_record
from guavajam.validate_sources import parse_document
from guavajam_test_support.discovery_fixture import Publisher
from a_guavajam_static_website_generator.site import build_site

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def git(*arguments):
    return subprocess.check_output(['git', *arguments], cwd=software, text=True).strip()

files = {path.relative_to(source).as_posix(): sha(path) for path in source.rglob('*') if path.is_file()}
assert not any(token in path.read_text() for path in (source / 'content').rglob('*.md') for token in ('EVIDENCE_COMMIT', 'SOFTWARE_COMMIT'))
origin_manifest = json.loads((origin / reference.MANIFEST).read_bytes())
origin_paths = [*origin_manifest['files'], reference.MANIFEST]
origin_called = []
def verify_origin(manifest):
    assert manifest == origin_manifest, 'Candidate manifest differs from exact origin regeneration'
    for name in origin_paths:
        assert (source / name).read_bytes() == (origin / name).read_bytes(), name
    assert git('rev-parse', origin_manifest['origin']['revision'] + '^{tree}') == origin_manifest['origin']['tree']
    origin_called.append(True)

selected = reference.source_identity(software)
assert selected['revision'] == args.expected_software
assert selected['tree'] == git('rev-parse', args.expected_software + '^{tree}')
runtime_paths = ['src', 'some-implementations', 'mise.toml', 'pyproject.toml', 'uv.lock', 'package.json', 'package-lock.json']
runtime_changes = git('diff', '--name-only', origin_manifest['origin']['revision'], selected['revision'], '--', *runtime_paths).splitlines()
assert runtime_changes == ['some-implementations/a-guavajam-static-website-generator/Dockerfile']
applicability = 'Program sources, package definitions, dependency locks and generated declarations are unchanged. The Docker build now installs its Python environment at the final path, correcting installed command interpreter paths; the installed-command and external-file workflow checks cover that correction.'
reference.verified_tools()
reference.check_work(source, verify_origin=verify_origin, require_workflow_compatibility=True)
assert origin_called == [True]

accepted = 'ade7db498d365e3a21fff2ad3d59c22a1b190994'
unchanged = ['content/manuscript.md', *origin_paths]
for name in unchanged:
    raw = subprocess.check_output(['git', 'show', accepted + ':' + name], cwd=software)
    assert raw == (source / name).read_bytes(), 'Accepted source changed: ' + name

inventory, workflows, contracts = [], {}, []
for path in sorted((source / 'content').rglob('*.md')):
    relative = path.relative_to(source).as_posix()
    if relative == 'content/manuscript.md':
        inventory.append(relative)
        continue
    facts, fields, _ = split_frontmatter(path.read_text())
    metadata = dict(fields)
    inventory.append(relative)
    if metadata['type'] == 'guided workflow':
        ast, anchors, *_ = load_gfm_record(path, root=source)
        workflows[path.name] = {'title': facts['title'], 'metadata': metadata, 'anchors': len(anchors),
            'page': 'supporting/' + path.stem + '.html',
            'command_cells': len([node for node in walk(ast['blocks'])
                                  if node['t'] == 'CodeBlock' and node['c'][0][1] in (['sh'], ['bash'])])}
    else:
        contracts.append(path.name)
assert (len(inventory), len(workflows), len(contracts)) == (57, 11, 45)

publisher = Publisher(output / 'publisher')
shutil.rmtree(publisher.repo / 'content')
shutil.copytree(source / 'content', publisher.repo / 'content')
revision = publisher.publish('Synthetic workflow compatibility candidate')
site = output / 'site'
build_site(publisher.repo, site, **publisher.trust, repository='https://qualification.example/guavajam.git')
read = site / 'editions' / revision / 'read'
for relative in inventory:
    path = Path(relative)
    target = read / ('index.html' if path.name == 'manuscript.md' else 'supporting/' + path.stem + '.html')
    assert target.is_file(), str(target)
    if path.name != 'manuscript.md':
        assert target.with_suffix('.gfm').read_bytes() == (source / relative).read_bytes(), relative
assert files == {path.relative_to(source).as_posix(): sha(path) for path in source.rglob('*') if path.is_file()}
assert selected == reference.source_identity(software)
report = {'software': selected, 'origin': origin_manifest['origin'],
          'native_check': {'passed': True, 'complete_origin_regeneration_matched': origin_paths,
                           'compatibility_required': True, 'reading_graph': 'passed', 'first_work_cells': 'passed'},
          'applicability': {'review': applicability, 'reviewed_paths': runtime_paths, 'changed_runtime_paths': runtime_changes},
          'accepted_edition': accepted, 'accepted_source_unchanged': unchanged,
          'source_sha256': files, 'documents': len(inventory), 'contracts': len(contracts), 'workflows': workflows,
          'render': {'site': str(site), 'synthetic_revision': revision, 'read': str(read),
                     'documents': len(inventory), 'supporting_source_downloads_match': 56},
          'scope': 'final source, complete origin custody, current compatibility checks and full synthetic rendering'}
(output / 'receipt.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({'documents': len(inventory), 'workflows': len(workflows), 'contracts': len(contracts),
                  'origin_files_and_manifest': len(origin_paths), 'rendered_source_downloads_match': 56,
                  'receipt': str(output / 'receipt.json')}))
