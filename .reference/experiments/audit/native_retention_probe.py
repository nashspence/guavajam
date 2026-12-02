"""Read-only design probe: real native retention scan over disposable Git objects.

No provider access, actual collection/apply, or repository mutation outside temp.
The remote branch inventory is fixed in-memory; real Git fetches use a local remote.
This tests retention root selection, not source validation/signature acceptance.
Run: python native_retention_probe.py --source /path/to/guavajam-checkout
The two native retention owners must match the inspected base.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source', type=Path, required=True)
SOURCE = parser.parse_args().source.resolve(strict=True)
BASE = 'c03796e3bae2ba57f8d93909badb8a8dcb580f13'
NATIVE_INPUTS = {
    'src/guavajam/manage_assets.py': '44c98198d2cc9afd8f054afd963471f82aa22f06',
    'src/guavajam/object_store.py': 'd056a8f990a012c3ceb4c2d2f593e58caafa341e',
}
for path, expected in NATIVE_INPUTS.items():
    raw = (SOURCE / path).read_bytes()
    actual = hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()
    if actual != expected:
        raise ValueError('not the inspected native blob: ' + path)
# Importing the reviewed owners must not write bytecode into the source checkout.
sys.dont_write_bytecode = True
sys.path.insert(0, str(SOURCE / 'src'))
from guavajam.manage_assets import retained_assets, scan_blobs, candidates
from guavajam.object_store import StoredObject, RELEASE_PREFIX, GRACE_DAYS

DIGEST = 'ab' * 32
KEY = 'sha256/' + DIGEST + '.svg'
ENV = {**os.environ, 'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_SYSTEM': os.devnull}

def git(repo, *args):
    return subprocess.run(['git', *args], cwd=repo, env=ENV,
                          capture_output=True, text=True, check=True).stdout.strip()

def commit(repo, message):
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', message)
    return git(repo, 'rev-parse', 'HEAD')

with patch.dict(os.environ, ENV), tempfile.TemporaryDirectory(prefix='guavajam-native-retention-') as temporary:
    root = Path(temporary)
    origin = root / 'origin.git'
    repo = root / 'source'
    repo.mkdir()
    git(root, 'init', '--bare', '-q', str(origin))
    git(repo, 'init', '-q', '-b', 'main')
    git(repo, 'config', 'user.name', 'Retention fixture')
    git(repo, 'config', 'user.email', 'fixture@example.test')
    git(repo, 'remote', 'add', 'origin', str(origin))
    (repo / 'README.md').write_text('Administrative/software history.\n')
    main = commit(repo, 'Software root')
    git(repo, 'switch', '--orphan', 'guavajam')
    (repo / 'content').mkdir()
    manuscript = repo / 'content/manuscript.md'
    manuscript.write_text('Historical asset https://assets.example.test/' + KEY + '\n')
    historical = commit(repo, 'Historical publication-shaped source')
    manuscript.write_text('Current source no longer references that asset.\n')
    publication = commit(repo, 'Remove current image reference')
    git(repo, 'switch', 'main')
    git(repo, 'push', '-q', 'origin', 'main', 'guavajam')
    roots = {'branch:main': main, 'branch:guavajam': publication}
    with patch('guavajam.manage_assets.remote_roots', return_value=roots):
        observed = retained_assets(repo, 'fixture/repository')
    all_publication_objects = set(git(repo, 'rev-list', '--objects', '--no-object-names', publication).splitlines())
    supplemental = scan_blobs(repo, all_publication_objects)
    now = 2_000_000_000
    old = int((now - (GRACE_DAYS + 1) * 86400) * 1000)
    stored = StoredObject(KEY, 'version-one', '"fixture-etag"', 1, old, 'image/svg+xml')
    release = StoredObject(RELEASE_PREFIX + KEY.removeprefix('sha256/') + '.json',
                           'release-one', '"release-etag"', 1, old, 'application/json')
    result = {
        'native_base_commit': BASE,
        'source_checkout_commit': git(SOURCE, 'rev-parse', 'HEAD'),
        'native_input_blobs': NATIVE_INPUTS,
        'git_version': git(SOURCE, '--version'),
        'python_version': sys.version.split()[0],
        'actual_retained_assets_misses_historical_publication_digest': DIGEST not in observed,
        'same_native_scanner_over_complete_publication_ancestry_finds_digest': DIGEST in supplemental,
        'native_candidate_selection_includes_old_unreleased_asset': KEY in candidates([stored], observed, now),
        'adding_complete_publication_scan_protects_old_unreleased_asset': KEY not in candidates([stored], observed | supplemental, now),
        'existing_released_mapping_protects_asset_even_without_digest': KEY not in candidates([stored, release], observed, now),
        'limits': ['Only the two retention owner blobs are pinned; this is not installed-distribution qualification.', 'Remote inventory is stubbed; Git transport is local.', 'No provider API, collection apply, or real deletion.', 'Publication-shaped source is not validated or signed in this probe.'],
    }
    assert all(value for name, value in result.items() if isinstance(value, bool))
    print(json.dumps(result, indent=2))
