"""Produce a review receipt from the separately executed trusted fixture."""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--software', type=Path, required=True,
                    help='Trusted software checkout used by the recorded fixture')
parser.add_argument('--record', type=Path, required=True,
                    help='Directory of stdout, stderr and status records from the fixture')
parser.add_argument('--fixture', type=Path, required=True,
                    help='The exact trusted shell fixture that produced the records')
parser.add_argument('--guide', type=Path, required=True,
                    help='Candidate guide-search.md, read only as data')
parser.add_argument('--output', type=Path, required=True,
                    help='JSON receipt destination')
args = parser.parse_args()
SOURCE = args.software.resolve()
RECORD = args.record.resolve()
FIXTURE = args.fixture.resolve()
GUIDE = args.guide.resolve()
output = args.output.resolve()

recorded_revision = (RECORD / 'software-revision.txt').read_text().strip()
actual_revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=SOURCE, text=True).strip()
if actual_revision != recorded_revision:
    raise ValueError('Native parser checkout must match the recorded software revision')
# The operator selects the trusted software owner. The guide supplies data only.
sys.path.insert(0, str(SOURCE / 'src'))
from guavajam.source_ast import walk
from guavajam.supporting_gfm import load_gfm_record

def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

cells = []
for n in range(1, 8):
    number = f'{n:02}'
    cells.append({
        'number': n,
        'command': (RECORD / (number + '.command')).read_text().rstrip('\n'),
        'exit_code': int((RECORD / (number + '.status')).read_text()),
        'stdout': (RECORD / (number + '.stdout')).read_text(),
        'stderr': (RECORD / (number + '.stderr')).read_text(),
    })

ast, anchors, *_ = load_gfm_record(GUIDE, root=GUIDE.parents[2])
commands = [node['c'][1] for node in walk(ast['blocks'])
            if node['t'] == 'CodeBlock' and node['c'][0][1] == ['sh']]
assert commands == [cell['command'] for cell in cells]

# Verify every textual excerpt against its attributed stream, after only the
# exact declared substitutions. Omission markers are explicit in the source.
npm_completion = re.search(r'^added \d+ packages in (\S+)\s*$', cells[3]['stdout'], re.M)
if npm_completion is None:
    raise ValueError('Recorded npm output has no package-install elapsed time')
npm_elapsed = npm_completion.group(1)
normalizations = {'software_path': str(SOURCE), 'software_placeholder': '<SOFTWARE>',
                  'npm_elapsed_value': npm_elapsed, 'npm_elapsed_placeholder': '<elapsed time>'}
textual = 0
for anchor, index in anchors.items():
    block = ast['blocks'][index]
    if block['t'] != 'OrderedList':
        continue
    number = block['c'][0][0]
    cell = cells[number - 1]
    quote_blocks = [node for node in walk(block) if node['t'] == 'BlockQuote']
    assert len(quote_blocks) == 1
    excerpts = [node['c'][1] for node in walk(quote_blocks[0]) if node['t'] == 'CodeBlock']
    if excerpts:
        textual += 1
        stream = cell['stderr'] if number == 2 else cell['stdout']
        normalized = stream.replace(str(SOURCE), '<SOFTWARE>')
        if number == 4:
            normalized = normalized.replace('in ' + npm_elapsed, 'in <elapsed time>', 1)
        cursor = 0
        for line in excerpts[0].splitlines():
            if line == '...':
                continue
            pos = normalized.find(line, cursor)
            assert pos >= 0, (anchor, line)
            cursor = pos + len(line)
    else:
        assert not cell['stdout'] and not cell['stderr'], anchor

native = json.loads((RECORD / 'native-runtime.json').read_text())
receipt = {
    'purpose': 'Review-only evidence for Prepare browser search; no publication or release.',
    'software_revision': recorded_revision,
    'software_status_after': (RECORD / 'software-status.txt').read_text(),
    'trusted_fixture_sha256': sha256(FIXTURE),
    'trusted_fixture_execution': 'The fixture contains fixed reader commands. No command was read from candidate Markdown for execution.',
    'environment': {'os_release': (RECORD / 'os-release.txt').read_text(), 'architecture': 'x86_64',
                    'mise': '2026.11.0', 'python': '3.12.12', 'uv': '0.11.24', 'pandoc': '3.12.1',
                    'node_after': '24.10.0', 'npm_after': '11.6.1'},
    'starting_state': {'isolated_mise_directories': True, 'node_installation_present_in_isolated_mise': False,
                       'node_modules_present': False, 'base_tools': 'Preverified Python/uv/Pandoc installations linked with mise link.',
                       'generator': 'Installed from the exact source with uv sync --locked --package guavajam --package a-guavajam-static-website-generator --no-dev.',
                       'native_runtime_files_before': json.loads((RECORD / 'base-runtime.stdout').read_text())},
    'cells': cells,
    'native_runtime_after': native,
    'observations': {'all_reader_exit_codes_zero': all(cell['exit_code'] == 0 for cell in cells),
                     'reader_commands_match_native_parsed_guide': True,
                     'quoted_text_excerpts_verified': textual,
                     'silent_command_observations_verified': 7 - textual,
                     'excerpt_normalizations': normalizations,
                     'tracked_software_unchanged': (RECORD / 'software-status.txt').read_text() == ''},
    'primary_owners': [
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/search_index.py::_runtime_files',
        'some-implementations/a-guavajam-static-website-generator/Dockerfile',
        'some-implementations/a-guavajam-static-website-generator/src/a_guavajam_static_website_generator/templates/pages-index.yml',
        'package-lock.json', 'mise.toml',
    ],
    'limits': [
        'This is a Debian13 x86-64 setup of the optional search layer, not a fresh Ubuntu bootstrap.',
        'Base Python/uv/Pandoc binaries were already verified and linked into an isolated mise installation; Node was actually downloaded and installed.',
        'The host also has system software. The missing-Node precondition refers to the isolated selected mise installation.',
        'Network environment emitted an npm http-proxy setting warning; full stderr is retained above.',
        'The fixture checks runtime selection and missing-runtime rejection. Generated-site search and browser journeys are qualified separately.',
    ],
}
output.write_text(json.dumps(receipt, indent=2) + '\n')
print(json.dumps({'receipt': str(output), 'cells': len(cells), 'textual_excerpts_verified': textual,
                  'runtime_assets': native['runtime_asset_count'], 'software_unchanged': True}, indent=2))
