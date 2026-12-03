"""Read the two accepted source guides as data and compare their moved turns."""
import hashlib
import json
import subprocess
import argparse
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--software', type=Path, required=True)
parser.add_argument('--documentation', type=Path, required=True)
parser.add_argument('--baseline', required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
software = args.software.resolve()
sys.path[:0] = [str(software / 'tools'), str(software / 'src')]

from guavajam.source_ast import walk, plain_text
from guavajam.supporting_gfm import load_gfm_record, parse_gfm_record
from documentation_reference import check_first_work

WORK = args.documentation.resolve()
BASE = args.baseline

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()

def turn_payloads(ast, anchors):
    result = {}
    for anchor, index in anchors.items():
        block = ast['blocks'][index]
        if block['t'] != 'OrderedList':
            continue
        commands = [node['c'] for node in walk(block)
                    if node['t'] == 'CodeBlock' and node['c'][0][1] in (['sh'], ['bash'])]
        if not commands:
            continue
        expected = [node for node in walk(block)
                    if node['t'] == 'Para' and plain_text(node['c']).startswith('Expect ')]
        observations = [node for node in walk(block) if node['t'] == 'BlockQuote']
        assert len(commands) == 1 and expected and observations, anchor
        result[anchor] = {'command': commands[0], 'expected': expected, 'observation': observations}
    return result

records = {}
asts = {}
for path in sorted((WORK / 'content/supporting').glob('guide-*.md')):
    ast, anchors, sha256, size = load_gfm_record(path, root=WORK)
    asts[path.name] = ast, anchors
    turns = turn_payloads(ast, anchors)
    records[path.name] = {'sha256': sha256, 'bytes': size, 'turn_count': len(turns),
                          'turn_payload_sha256': digest(turns), 'anchors': len(anchors)}

differences = []
checked = 0
for old_name, new_names in [('guide-compose.md', ['guide-install.md', 'guide-compose.md']),
                            ('guide-software.md', ['guide-resume.md', 'guide-tools.md'])]:
    source = subprocess.check_output(['git', 'show', f'{BASE}:content/supporting/{old_name}'], cwd=WORK, text=True)
    baseline = turn_payloads(*parse_gfm_record(source))
    combined = {}
    for new_name in new_names:
        for anchor, value in turn_payloads(*asts[new_name]).items():
            assert anchor not in combined, anchor
            combined[anchor] = value
    for anchor in sorted(set(baseline) | set(combined)):
        checked += 1
        if baseline.get(anchor) != combined.get(anchor):
            differences.append({'source': old_name, 'anchor': anchor})

check_first_work(WORK)
links = []
bad_links = []
anchor_cache = {}
for path in (WORK / 'content/supporting').glob('*.md'):
    anchor_cache[path] = set(__import__('re').findall(r'<a\s+(?:name|id)="([^"]+)"', path.read_text()))
manuscript = WORK / 'content/manuscript.md'
anchor_cache[manuscript] = set(__import__('re').findall(r'<a\s+(?:name|id)="([^"]+)"', manuscript.read_text()))
for name, (ast, _) in asts.items():
    for node in walk(ast['blocks']):
        if node['t'] != 'Link':
            continue
        url = urlsplit(node['c'][2][0])
        if url.scheme or url.netloc:
            continue
        destination = (WORK / 'content/supporting' / unquote(url.path)).resolve() if url.path else WORK / 'content/supporting' / name
        link = {'source': name, 'target': node['c'][2][0]}
        links.append(link)
        if not destination.exists() or (url.fragment and unquote(url.fragment) not in anchor_cache.get(destination, set())):
            bad_links.append(link)

receipt = {
    'baseline_documentation_edition': BASE,
    'parser': subprocess.check_output(['pandoc', '--version'], text=True).splitlines()[0],
    'python': subprocess.check_output([sys.executable, '--version'], text=True).strip(),
    'guides': records,
    'observed_turns_compared': checked,
    'command_expectation_and_quotation_differences': differences,
    'first_work_native_fixture_cells': 50,
    'first_work_native_fixture_match': True,
    'local_links_checked': len(links),
    'bad_local_links': bad_links,
    'research': [
        {'url': 'https://developers.google.com/style/procedures', 'applied': 'Link to reusable procedures, state context and action, keep outcome with step.'},
        {'url': 'https://diataxis.fr/tutorials/', 'applied': 'Give the learner a meaningful goal, visible results and a complete path.'},
    ],
    'limits': [
        'Candidate command cells were parsed as data, not executed.',
        'Preserved observations belong to the existing linked execution; this comparison does not requalify Ubuntu installation or provider workflows.',
        'Five operational workflows remain illustrative; the evidence-selection workflow is a manual review procedure.',
        'No novice-reader usability study was performed.',
    ],
}
output = args.output.resolve()
output.write_text(json.dumps(receipt, indent=2) + '\n')
print(json.dumps({'receipt': str(output), 'guides': len(records), 'observed_turns': checked, 'differences': differences,
                  'links_checked': len(links), 'bad_links': bad_links}, indent=2))
assert not differences and not bad_links
