"""Check workflow source/evidence custody as inert data; do not execute or authenticate a receipt."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import subprocess

import documentation_reference as reference
from guavajam.source_ast import plain_text, walk
from guavajam.supporting_gfm import load_gfm_record, parse_gfm_record
from guavajam.supporting_metadata import split_frontmatter

INDEX_SCHEMA = 'guavajam.workflow-custody.v1'
EXERCISE_SCHEMA = 'guavajam.workflow-exercise.v1'
REPORT_SCHEMA = 'guavajam.workflow-custody-report.v1'
RETAINED_BASELINE = 'ade7db498d365e3a21fff2ad3d59c22a1b190994'
RETAINED_RECORD = 'https://github.com/nashspence/guavajam/actions/runs/47118847940'
RETAINED_ENVIRONMENT = {'os': 'ubuntu 24.04', 'architecture': 'x86-64', 'shell': 'bash'}
RETAINED_TURNS = {'guide-install.md': 58, 'guide-compose.md': 50,
                  'guide-resume.md': 14, 'guide-tools.md': 10}
MAX_RECORD_BYTES = 32 * 1024 * 1024


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def object_digest(value):
    return digest(reference.encoded(value))


def read_json(path):
    path = Path(path).absolute()
    if path.resolve(strict=True) != path or not path.is_file() or path.stat().st_size > MAX_RECORD_BYTES:
        raise ValueError('evidence must be a bounded regular file without symlinks')
    raw = path.read_bytes()
    def unique(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError('duplicate evidence field: ' + key)
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=unique), digest(raw)


def environment(value, label):
    if not isinstance(value, dict) or set(value) - set(reference.WORKFLOW_COMPATIBILITY_FIELDS):
        raise ValueError('unexpected compatibility fields: ' + label)
    reference.check_workflow_compatibility(value, Path(label))
    return value


def software_identity(value):
    if (not isinstance(value, dict) or set(value) != {'revision', 'tree'}
            or any(not isinstance(v, str) or not re.fullmatch('[0-9a-f]{40}', v) for v in value.values())):
        raise ValueError('evidence requires exact software revision and tree identities')
    return value


def command_cells(ast, anchors):
    cells = []
    for anchor, index in sorted(anchors.items(), key=lambda item: item[1]):
        for node in walk(ast['blocks'][index]):
            if node['t'] == 'CodeBlock' and node['c'][0][1] in (['sh'], ['bash']):
                cells.append({'anchor': anchor, 'command': node['c'][1].rstrip('\n')})
    return cells


def retained_labels(source):
    """Convert only the original editorial captions; leave commands and quotations intact."""
    return re.sub(r'(?m)^( +)Expect ', r'\1Observed ', source).replace(
        'after entering your value', 'after the selected value was entered').replace(
        'Enter the requested value.]*', 'The selected value was entered.]*')


def retained_payload(ast, anchors):
    turns = []
    for anchor, index in sorted(anchors.items(), key=lambda item: item[1]):
        block = ast['blocks'][index]
        commands = [node['c'] for node in walk(block)
                    if node['t'] == 'CodeBlock' and node['c'][0][1] in (['sh'], ['bash'])]
        if not commands:
            continue
        expectations = [node for node in walk(block)
                        if node['t'] == 'Para' and plain_text(node['c']).startswith(('Expect ', 'Observed '))]
        observations = [node for node in walk(block) if node['t'] == 'BlockQuote']
        if block['t'] != 'OrderedList' or len(commands) != 1 or not expectations or not observations:
            raise ValueError('retained command lacks its original expectation or observation: ' + anchor)
        turns.append({'anchor': anchor, 'command': commands[0],
                      'expectations': expectations, 'observations': observations})
    return {'turns': turns, 'quotations': [node for node in walk(ast['blocks']) if node['t'] == 'BlockQuote']}


def baseline_source(name):
    return subprocess.check_output(['git', 'show', RETAINED_BASELINE + ':content/supporting/' + name],
                                   cwd=reference.ROOT, text=True, stderr=subprocess.PIPE)


def check_retained(name, case, ast, anchors):
    if (name not in RETAINED_TURNS or case.get('baseline_revision') != RETAINED_BASELINE
            or case.get('source_record') != RETAINED_RECORD or case.get('environment') != RETAINED_ENVIRONMENT):
        raise ValueError('retained evidence must identify the reviewed baseline and original recording: ' + name)
    source = baseline_source(name)
    baseline = retained_payload(*parse_gfm_record(source))
    current = retained_payload(ast, anchors)
    revised = retained_payload(*parse_gfm_record(retained_labels(source)))
    if len(baseline['turns']) != RETAINED_TURNS[name] or current not in (baseline, revised):
        raise ValueError('retained commands, expectations or quotations changed: ' + name)
    return {'kind': 'retained', 'baseline_revision': RETAINED_BASELINE,
            'baseline_document_sha256': digest(source.encode()), 'source_record': RETAINED_RECORD,
            'turns': len(baseline['turns']), 'payload_sha256': object_digest(baseline)}


def expected_exit(name, step):
    source = (reference.ROOT / 'tests/repository/first_work.sh').read_text()
    rollback = source.split('# cell rollback\n', 1)[1].split('# cell unchanged\n', 1)[0].rstrip('\n')
    return 1 if name == 'guide-compose.md' and step['anchor'] == 'rollback' and step['command'] == rollback else 0


def check_exercise(name, case, ast, anchors, index_path, software):
    relative = Path(case.get('receipt', ''))
    if relative.is_absolute() or not relative.parts or '..' in relative.parts:
        raise ValueError('receipt path must stay within the evidence directory: ' + name)
    receipt, sha256 = read_json(index_path.parent / relative)
    if not isinstance(case.get('receipt_sha256'), str) or case['receipt_sha256'] != sha256:
        raise ValueError('receipt SHA-256 differs from selected evidence: ' + name)
    if (not isinstance(receipt, dict) or receipt.get('schema') != EXERCISE_SCHEMA
            or software_identity(receipt.get('software')) != software):
        raise ValueError('exercise software differs from selected evidence: ' + name)
    if case.get('workflow', name) != name or not isinstance(receipt.get('workflows'), dict):
        raise ValueError('exercise must identify this workflow: ' + name)
    recorded = receipt['workflows'].get(name)
    if not isinstance(recorded, dict):
        raise ValueError('exercise receipt has no selected workflow: ' + name)
    conditions = environment(recorded.get('environment', receipt.get('environment')), name)
    if conditions != case['environment']:
        raise ValueError('exercise conditions differ from declared compatibility: ' + name)
    steps = recorded.get('steps')
    if not isinstance(steps, list) or any(not isinstance(step, dict) for step in steps):
        raise ValueError('exercise receipt requires recorded command steps: ' + name)
    cells = command_cells(ast, anchors)
    if [{'anchor': step.get('anchor'), 'command': step.get('command')} for step in steps] != cells:
        raise ValueError('workflow command cells differ from recorded steps: ' + name)
    for step in steps:
        status = step.get('exit_code')
        if (type(status) is not int or status != expected_exit(name, step)
                or step.get('expected_exit_code', status) != status
                or any(not isinstance(step.get(stream), str) for stream in ('stdout', 'stderr'))):
            raise ValueError('exercise has an unexpected status or missing output streams: ' + name)
    checks = recorded.get('checks')
    if (not isinstance(checks, list) or not checks
            or any(not isinstance(check, dict) or not isinstance(check.get('name'), str)
                   or not check['name'].strip() or check.get('passed') is not True
                   or not isinstance(check.get('observation'), (str, dict, list))
                   or not check['observation']
                   or isinstance(check['observation'], str) and not check['observation'].strip()
                   for check in checks)):
        raise ValueError('exercise requires successful named checks with retained observations: ' + name)
    return {'kind': 'exercise', 'receipt': relative.as_posix(), 'receipt_sha256': sha256,
            'receipt_workflow': case.get('workflow', name), 'steps': len(steps),
            'checks': [check['name'] for check in checks]}


def check_workflows(documentation, index_path):
    documentation, index_path = Path(documentation).absolute(), Path(index_path).absolute()
    index, index_sha256 = read_json(index_path)
    if not isinstance(index, dict) or index.get('schema') != INDEX_SCHEMA or not isinstance(index.get('workflows'), dict):
        raise ValueError('invalid workflow custody index')
    software = software_identity(index.get('software'))
    documents = {}
    for path in sorted((documentation / 'content/supporting').glob('*.md')):
        _, fields, _ = split_frontmatter(path.read_text())
        metadata = dict(fields)
        if metadata.get('type') in ('workflow', 'guided workflow'):
            reference.check_workflow_compatibility(metadata, path.relative_to(documentation))
            documents[path.name] = (path, metadata)
    if len({metadata['type'] for _, metadata in documents.values()}) > 1:
        raise ValueError('mixed historical and current workflow vocabulary')
    if not documents or set(index['workflows']) != set(documents):
        raise ValueError('custody index must cover every workflow exactly once')
    results = {}
    for name, (path, metadata) in documents.items():
        case = index['workflows'][name]
        if not isinstance(case, dict):
            raise ValueError('invalid workflow custody case: ' + name)
        conditions = environment(case.get('environment'), name)
        declared = {key: metadata[key] for key in reference.WORKFLOW_COMPATIBILITY_FIELDS if key in metadata}
        if declared != conditions:
            raise ValueError('document compatibility differs from its evidence: ' + name)
        ast, anchors, source_sha256, _ = load_gfm_record(path, root=documentation)
        if case.get('kind') == 'retained':
            result = check_retained(name, case, ast, anchors)
        elif case.get('kind') == 'exercise':
            result = check_exercise(name, case, ast, anchors, index_path, software)
        else:
            raise ValueError('unknown workflow evidence kind: ' + name)
        results[name] = {**result, 'source_sha256': source_sha256, 'environment': declared}
    return {'schema': REPORT_SCHEMA, 'index_sha256': index_sha256, 'software': software,
            'workflows': results,
            'scope': 'source and receipt custody; recorded claims still require review of the independently run fixtures'}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--documentation', type=Path, required=True)
    parser.add_argument('--index', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        report = check_workflows(args.documentation, args.index)
        with args.output.open('xb') as stream:
            stream.write(reference.encoded(report))
    except (ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        parser.exit(1, 'Workflow qualification failed: ' + str(exc) + '\n')
    print('Workflow custody: ' + str(len(report['workflows'])) + ' workflows passed')


if __name__ == '__main__':
    main()
