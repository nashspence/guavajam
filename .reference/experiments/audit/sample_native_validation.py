"""Reference-only audit of the original and corrected generated sample.

Run from a checkout containing this reference branch and its original history:
    python .reference/experiments/audit/sample_native_validation.py \
        --source /path/to/native-guavajam-checkout \
        --pandoc /path/to/pandoc-3.12.1/bin/pandoc

The selected native source must match the inspected base for the two validator
owners. No signing, rendering, publication, provider access or repository writes.
The small authored manuscript exists only inside a disposable directory.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
BASE = 'c03796e3bae2ba57f8d93909badb8a8dcb580f13'
ORIGINAL = '4b3289d3041840ba17bf4ce8fe52762565f87968'
SAMPLE = '.reference/experiments/contract-generation-sample/content'
ORIGINAL_HASH = '8ca3d54fdefbfd8c44ac14ae08c4303d7bdabd3c1bde35d52e872f0d3ef374ca'
EXPECTED_ERROR = 'content/supporting/contract-reference.md: supporting links require an explicit local fragment, HTTPS or mailto URL'


def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args])


def run(source, pandoc):
    reference = Path(__file__).resolve().parents[3]
    for path in ('src/guavajam/validate_sources.py', 'src/guavajam/supporting_gfm.py'):
        assert (source / path).read_bytes() == git(source, 'show', BASE + ':' + path), path
    os.environ['PATH'] = str(pandoc.parent) + os.pathsep + os.environ['PATH']
    sys.path.insert(0, str(source / 'src'))
    from guavajam.validate_sources import validate_repository
    from guavajam.supporting_gfm import load_gfm_record
    import yaml
    original = git(reference, 'show', ORIGINAL + ':' + SAMPLE + '/supporting/contract-reference.gfm')
    corrected = (reference / SAMPLE / 'supporting/contract-reference.gfm').read_bytes()
    structured = (reference / SAMPLE / 'reference/contract.json').read_bytes()
    assert hashlib.sha256(original).hexdigest() == ORIGINAL_HASH
    assert hashlib.sha256(structured).hexdigest() == 'dce4227f13924ff3c8561a3739567a5decc4cac1f9aacc7ce67a1763e1d785ee'
    link = b' [Machine projection](../reference/contract.json).'
    assert original.count(link) == 1 and corrected == original.replace(link, b'')
    version = subprocess.check_output([str(pandoc), '--version'], text=True).splitlines()[0]
    assert version == 'pandoc 3.12.1'
    assert subprocess.check_output(['pandoc', '--version'], text=True).splitlines()[0] == version
    with tempfile.TemporaryDirectory(prefix='guavajam-sample-format-audit-') as temporary:
        root = Path(temporary)
        supporting = root / 'content/supporting/contract-reference.md'
        supplement = root / 'content/reference/contract.json'
        supporting.parent.mkdir(parents=True)
        supplement.parent.mkdir(parents=True)
        supporting.write_bytes(original)
        supplement.write_bytes(structured)
        manuscript = root / 'content/manuscript.md'
        manuscript.write_text('''---
schema: guavajam.work.v1
title: Contract generation audit fixture
author: Example Author
language: en
rights: CC-BY-4.0
---

<a id="reference"></a>
## Reference

The [generated reference](supporting/contract-reference.md#catalog-export-trust) describes an experimental subset.
''', encoding='utf-8')
        paths = [path.relative_to(root) for path in (manuscript, supporting, supplement)]
        original_errors = validate_repository(root, paths, enforce_version=True)
        assert original_errors == [EXPECTED_ERROR], original_errors
        supporting.write_bytes(corrected)
        manuscript.write_text(manuscript.read_text(encoding='utf-8') + '\nThe [machine projection](reference/contract.json) is an inert supplement.\n', encoding='utf-8')
        errors = validate_repository(root, paths, enforce_version=True)
        _, anchors, digest, size = load_gfm_record(supporting, root=root)
        assert errors == [], errors
        assert len(anchors) == 31
        assert digest == hashlib.sha256(corrected).hexdigest() and size == len(corrected)
        return {
            'experiment': 'native validation of original and corrected sample composition',
            'native_source_commit': BASE,
            'original_reference_commit': ORIGINAL,
            'python': sys.version.split()[0], 'pandoc': version, 'pyyaml': yaml.__version__,
            'exact_original_sample_validation_errors': original_errors,
            'minimal_adjustment': 'Move the inert JSON download link from supporting prose to the manuscript; no native format changes.',
            'corrected_validation_errors': errors, 'corrected_supporting_anchor_count': len(anchors),
            'original_supporting_sha256': hashlib.sha256(original).hexdigest(),
            'original_supporting_bytes': len(original),
            'corrected_supporting_sha256': digest, 'corrected_supporting_bytes': size,
            'limits': [
                'The two validator owners and original sample bytes are verified; this is not full installed-distribution qualification.',
                'Python patch version is the host runtime, not the repository mise pin.',
                'No signing, discovery, renderer, browser, or provider qualification.',
                'Small sample validity does not establish complete reference coverage or readability.',
                'Fixture rights are synthetic test data, not a rights selection for the actual work.'
            ],
        }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--pandoc', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run(args.source.resolve(), args.pandoc.resolve()), indent=2))
