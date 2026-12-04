"""Exercise native-archive review commands with a real fixture capture as input."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

from workflow_session import digest, environment, environment_details, save, session, software

ROOT = Path(__file__).resolve().parents[2]
EXTRACTOR = 'a-chatgpt-conversation-archive-gfm-extractor'
CELLS = [
    ('list', '''printf '%s' 'Private archive path: ' >&2
IFS= read -r ARCHIVE
umask 077
REVIEW=$(mktemp -d)
printf '%s\\n' "$REVIEW"
a-chatgpt-conversation-archive-gfm-extractor "$ARCHIVE" --list'''),
    ('extract', '''printf '%s' 'Exact conversation ID: ' >&2
IFS= read -r ID
a-chatgpt-conversation-archive-gfm-extractor "$ARCHIVE" --conversation "$ID" \\
  --output "$REVIEW/review.md"'''),
    ('review-file', 'cat "$REVIEW/review.md"'),
    ('earlier-branch', '''printf '%s' 'Earlier branch tip: ' >&2
IFS= read -r TIP
a-chatgpt-conversation-archive-gfm-extractor "$ARCHIVE" --conversation "$ID" \\
  --tip "$TIP" --output "$REVIEW/earlier.md"'''),
    ('earlier-review', 'cat "$REVIEW/earlier.md"'),
]


def run(output, archive=None):
    output.mkdir(parents=True, exist_ok=False)
    receipt = {'schema': 'guavajam.workflow-exercise.v1', 'software': software(ROOT),
               'environment': environment(), 'details': environment_details(),
               'fixture_sha256': digest(__file__), 'workflows': {}, 'passed': False}
    save(output / 'receipt.json', receipt)
    if archive is None:
        captures = output / 'captures'
        runner = ROOT / 'some-implementations/a-chatgpt-conversation-archiver-browser-extension/tools/run_browser.py'
        result = subprocess.run([sys.executable, str(runner), '--output', str(captures)],
                                cwd=ROOT, text=True, capture_output=True)
        (output / 'capture.stdout').write_text(result.stdout)
        (output / 'capture.stderr').write_text(result.stderr)
        receipt['capture_setup'] = {'command': [sys.executable, str(runner), '--output', str(captures)],
                                    'exit_code': result.returncode,
                                    'scope': 'built extension; real Chromium permissions and download; synthetic service responses'}
        save(output / 'receipt.json', receipt)
        if result.returncode:
            raise RuntimeError('native fixture capture failed; see retained capture streams')
        archive = captures / 'happy.zip'
    archive = archive.resolve(strict=True)
    fixture_path = ROOT / 'tests/fixtures/capture/conversation.json'
    fixture = json.loads(fixture_path.read_text())
    with zipfile.ZipFile(archive) as source:
        native = source.read('conversations.json')
        assert json.loads(native) == [fixture]
        capture_report = json.loads(source.read('archive-manifest.json'))
        assert capture_report['native_graph']['sha256_conversations_json'] == hashlib.sha256(native).hexdigest()
    receipt['inputs'] = {'archive_sha256': digest(archive),
                         'native_conversations_sha256': hashlib.sha256(native).hexdigest(),
                         'fixture_sha256': digest(fixture_path),
                         'conversation_id': fixture['conversation_id'],
                         'current_node': fixture['current_node'], 'earlier_tip': 'a1'}
    selected_env = {**os.environ, 'PATH': str(Path(sys.executable).parent) + os.pathsep + os.environ['PATH']}
    with tempfile.TemporaryDirectory(prefix='guavajam-conversation-workflow-') as temporary:
        case = session(CELLS, output / 'steps', cwd=temporary,
                       env=selected_env,
                       inputs={'list': str(archive) + '\n',
                               'extract': fixture['conversation_id'] + '\n', 'earlier-branch': 'a1\n'},
                       state_names=['REVIEW'])
        receipt['workflows']['guide-conversations.md'] = case
        save(output / 'receipt.json', receipt)
        if case['exit_code']:
            raise RuntimeError('conversation workflow failed; see retained command streams')
        review = Path(case['state']['REVIEW'])
        try:
            current = (review / 'review.md').read_text()
            earlier = (review / 'earlier.md').read_text()
            listing = case['steps'][0]['stdout'].splitlines()[-1]
            assert json.loads(listing) == [fixture['conversation_id'], fixture['title']]
            assert 'Original question: use **bold**' in current
            assert 'Regenerated answer.' in current and 'Original answer.' not in current
            assert 'print("fixture")' in current
            assert 'Original answer.' in earlier and 'Regenerated answer.' not in earlier
            for text in (current, earlier):
                assert 'SYNTHETIC HIDDEN CONTEXT' not in text
                assert 'SYNTHETIC TOOL OUTPUT' not in text
                assert 'Edited branch answer.' not in text
                assert 'data-guavajam-speaker="assistant"' in text
                assert 'data-guavajam-speaker="user"' not in text
            assert (review / 'review.md').stat().st_mode & 0o777 == 0o600
            assert (review / 'earlier.md').stat().st_mode & 0o777 == 0o600
            for name in ('review.md', 'earlier.md'):
                shutil.copyfile(review / name, output / name)
            case['checks'] = [
                {'name': 'native input custody', 'passed': True,
                 'observation': 'The captured ZIP contains the exact supplied synthetic graph; its manifest hash matches conversations.json.'},
                {'name': 'selected branches', 'passed': True,
                 'observation': 'Default current_node a2 produced Regenerated answer; explicit tip a1 produced Original answer. Both retain the original user question, without the edited branch.'},
                {'name': 'review boundaries', 'passed': True,
                 'observation': 'Both new review files are mode 0600 outside Git. Assistant attribution survives; synthetic hidden context and tool output are absent. Code survives the default branch.'},
            ]
            receipt['outputs'] = {name: digest(output / name) for name in ('review.md', 'earlier.md')}
            receipt['passed'] = True
            save(output / 'receipt.json', receipt)
        finally:
            shutil.rmtree(review)
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--archive', type=Path, help='Existing synthetic happy.zip produced by the native built-extension fixture')
    args = parser.parse_args()
    result = run(args.output.absolute(), args.archive)
    print(json.dumps({'passed': result['passed'], 'receipt': str(args.output.absolute() / 'receipt.json')}))
