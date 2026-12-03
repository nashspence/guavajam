"""Review-only real rendering/recovery experiment; candidate source stays inert."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import sqlite3
import subprocess
import sys
from types import SimpleNamespace

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--software', type=Path, required=True)
parser.add_argument('--documentation', type=Path, required=True)
parser.add_argument('--baseline', required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--inspect-existing', action='store_true')
args = parser.parse_args()
software = args.software.resolve()
documentation = args.documentation.resolve()
output = args.output.resolve()
if not args.inspect_existing:
    output.mkdir(parents=True, exist_ok=False)
sys.path[:0] = [str(software / 'src'), str(software / 'tools'),
               str(software / 'tests/support'),
               str(software / 'some-implementations/a-guavajam-static-website-generator/src')]

import documentation_reference as reference
from guavajam_test_support.discovery_fixture import Publisher
from guavajam.supporting_metadata import split_frontmatter
from guavajam.source_archive import export, check
from guavajam.publication_commit import verify
from a_guavajam_static_website_generator.site import build_site
from a_guavajam_static_website_generator.facet_options import emit_options

manifest = reference.check_work(documentation)

def git_bytes(*words):
    return subprocess.check_output(['git', '-C', str(documentation), *words])

baseline_paths = git_bytes('ls-tree', '-r', '--name-only', args.baseline, 'content').decode().splitlines()
site = output / 'site'
if args.inspect_existing:
    repo = output / 'synthetic-publisher/source'
    publisher = SimpleNamespace(repo=repo, trust={'allowed_signers': output / 'synthetic-publisher/keys/allowed-signers'},
        git=lambda *words: subprocess.check_output(['git', '-C', str(repo), *words], text=True).strip())
    site_manifest = json.loads((site / 'SITE.json').read_bytes())
    old_revision, revision = site_manifest['publications'][-2:]
else:
    publisher = Publisher(output / 'synthetic-publisher')
    shutil.rmtree(publisher.repo / 'content')
    for name in baseline_paths:
        path = publisher.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(git_bytes('show', args.baseline + ':' + name))
    old_revision = publisher.publish('Synthetic copy of the prior accepted documentation')
    shutil.rmtree(publisher.repo / 'content')
    shutil.copytree(documentation / 'content', publisher.repo / 'content')
    revision = publisher.publish('Synthetic copy of the proposed documentation')
    site_manifest = build_site(publisher.repo, site, **publisher.trust,
                              repository='https://example.test/documentation.git')
before_refs = publisher.git('show-ref')
assert site_manifest['publications'][-2:] == [old_revision, revision]

document_records = []
source_checks = 0
for selected, names in ((old_revision, baseline_paths),
                        (revision, [p.relative_to(documentation).as_posix()
                                    for p in (documentation / 'content').rglob('*') if p.is_file()])):
    reader = site / 'editions' / selected / 'read'
    for name in names:
        path = Path(name)
        if path.suffix != '.md':
            continue
        manuscript = name == 'content/manuscript.md'
        reader_name = 'index.html' if manuscript else 'supporting/' + path.stem + '.html'
        source_name = 'source.gfm' if manuscript else 'supporting/' + path.stem + '.gfm'
        citation_name = 'source.citation.json' if manuscript else 'supporting/' + path.stem + '.citation.json'
        raw = subprocess.check_output(['git', '-C', str(publisher.repo), 'show', selected + ':' + name])
        assert (reader / source_name).read_bytes() == raw, name
        citation = json.loads((reader / citation_name).read_bytes())
        assert citation['revision'] == selected
        assert citation.get('document', 'content/manuscript.md') == name
        assert (reader / reader_name).is_file()
        source_checks += 1
        if selected == revision:
            assert (documentation / name).read_bytes() == raw, 'candidate changed after rendering: ' + name
            record = {'source': name, 'reader': reader_name, 'sha256': hashlib.sha256(raw).hexdigest()}
            if not manuscript:
                _, fields, _ = split_frontmatter(raw.decode())
                fields = dict(fields)
                record.update(type=fields['type'], basis=fields['basis'])
                html = (reader / reader_name).read_text()
                assert '<dt>type</dt><dd>' + fields['type'] + '</dd>' in html
                assert '<dt>basis</dt><dd>' + fields['basis'] + '</dd>' in html
            document_records.append(record)

old_reader = site / 'editions' / old_revision / 'read'
new_reader = site / 'editions' / revision / 'read'
assert (old_reader / 'supporting/related-approaches.html').is_file()
assert not (new_reader / 'supporting/related-approaches.html').exists()
assert '<dt>Basis</dt><dd>Generated</dd>' in (old_reader / 'supporting/reference-command-init.html').read_text()

facet_counts = []
for database in (site / 'history.sqlite', site / 'editions' / revision / 'search/documents.sqlite',
                 site / 'editions' / revision / 'search/passages.sqlite'):
    with sqlite3.connect(database) as connection:
        rows = connection.execute(
            'SELECT t.value,b.value,COUNT(*) FROM documents d '
            'JOIN editions e ON e.id=d.edition_id '
            'JOIN document_facets t ON t.document_id=d.id AND t.key=\'type\' '
            'JOIN document_facets b ON b.document_id=d.id AND b.key=\'basis\' '
            'WHERE e.revision=? GROUP BY t.value,b.value ORDER BY t.value,b.value', (revision,)).fetchall()
        assert rows == [('contract element', 'authored', 18), ('contract element', 'generated', 27),
                        ('guided workflow', 'authored', 11)], rows
    def items(descriptor):
        node = json.loads((database.parent / descriptor['url']).read_bytes())
        if 'items' in node:
            yield from node['items']
        else:
            for child in node['children']:
                yield from items(child)
    descriptor = emit_options(database)
    node = json.loads((database.parent / descriptor['url']).read_bytes())
    options = {item['key']: item for item in items(node['metadata'])}
    assert {'type', 'basis', 'component'} <= options.keys()
    assert {item['name'] for item in items(options['type']['values'])} == {'contract element', 'guided workflow'}
    facet_counts.append({'database': database.relative_to(site).as_posix(), 'counts': rows})

archive = output / 'archive'
assert export(publisher.repo, revision, archive, **publisher.trust) == 0
assert check(archive, revision, **publisher.trust) == 0
restored = output / 'restored.git'
subprocess.run(['git', 'clone', '--bare', str(archive / 'source.bundle'), str(restored)],
               check=True, capture_output=True)
assert verify(restored, revision, **publisher.trust, online_media=False)['revision'] == revision
assert publisher.git('show-ref') == before_refs

receipt = {
    'software_revision': reference.run('git', 'rev-parse', 'HEAD'),
    'software_tree': reference.run('git', 'rev-parse', 'HEAD^{tree}'),
    'reference_origin': manifest['origin'],
    'baseline_documentation_edition': args.baseline,
    'synthetic_old_revision': old_revision,
    'synthetic_revision': revision,
    'site': str(site),
    'source_and_citation_checks': source_checks,
    'current_documents': document_records,
    'facet_counts': facet_counts,
    'archive_roundtrip': True,
    'prior_documentation_preserved': True,
    'limits': ['Synthetic signatures exercise mechanics; they do not accept a real documentation edition.',
               'No candidate Markdown or repository program is executed.',
               'No public provider writes or new Ubuntu bootstrap were performed.']
}
(output / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
print(json.dumps({key: receipt[key] for key in ('software_revision', 'synthetic_revision',
      'source_and_citation_checks', 'archive_roundtrip', 'prior_documentation_preserved')}, indent=2))
print('Current documents:', len(document_records))
