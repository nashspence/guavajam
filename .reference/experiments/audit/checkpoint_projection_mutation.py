"""Audit-only counterexample: native parser reference does not prove behavior.

Run with Python 3.12 from any directory:
    python checkpoint_projection_mutation.py --source /path/to/guavajam-checkout

Only the exact seven input blobs recognized by PR #146's adjacent reference
probe are accepted. The probe is loaded relative to this script, so --source
may be a checkout of the inspected native base without the reference files.
The repository is read-only. Two copies of the inspected export module are
executed in memory; discovery is replaced by a recorder so the
experiment isolates automatic checkpoint forwarding rather than testing Git,
signatures, source validation, or accepted-history discovery end to end.
"""

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import types


def run(root):
    # Leave both the selected source and the reference checkout unchanged.
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(root / 'src'))
    probe_path = Path(__file__).resolve().parents[1] / 'contract_generation_probe.py'
    spec = importlib.util.spec_from_file_location('reference_probe', probe_path)
    probe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(probe)
    sources = probe.read_inputs(root)
    source_path = 'src/guavajam/export_catalog.py'
    old = 'old = read_catalog(previous) if previous else (read_catalog(output) if output.exists() else None)'
    new = 'old = read_catalog(previous) if previous else None'
    assert sources[source_path].count(old) == 1
    mutated = dict(sources)
    mutated[source_path] = sources[source_path].replace(old, new)
    assert probe.project(sources) == probe.project(mutated)
    assert probe.render(probe.project(sources)) == probe.render(probe.project(mutated))
    assert probe.trace(sources) != probe.trace(mutated)

    catalog = {'schema': 'guavajam.catalog.v1', 'hash_algorithm': 'sha1', 'tip': 'a' * 40,
               'editions': [{'revision': 'a' * 40, 'tree': 'b' * 40,
                             'published': '2026-12-01', 'message': 'Initial'}]}
    from guavajam.catalog import encoded
    observed = []
    for label, source in [('native', sources[source_path]), ('mutation', mutated[source_path])]:
        module = types.ModuleType('guavajam.audit_' + label)
        module.__package__ = 'guavajam'
        exec(compile(source, source_path + ':' + label, 'exec'), module.__dict__)
        seen = []

        def discovery(repo, **kwargs):
            seen.append(kwargs['previous'])
            return catalog, {'publications': ['a' * 40], 'tip': 'a' * 40}

        module.discover = discovery
        with tempfile.TemporaryDirectory(prefix='guavajam-accounting-audit-') as temporary:
            output = Path(temporary) / 'CATALOG.json'
            output.write_bytes(encoded(catalog))
            _, changed = module.export(Path(temporary), output)
            assert not changed
            assert output.read_bytes() == encoded(catalog)
            observed.append(seen[0])
    assert observed == [catalog, None]
    return {
        'experiment': 'automatic continuity checkpoint omission',
        'base_commit': probe.BASE,
        'reference_probe_sha256': hashlib.sha256(probe_path.read_bytes()).hexdigest(),
        'python_version': sys.version.split()[0],
        'source': source_path,
        'mutation': {'before': old, 'after': new},
        'native_witness': 'tests/guavajam/test_catalog_export.py::CatalogExportTests.test_last_export_is_automatically_a_continuity_checkpoint',
        'checks': {
            'pinned_input_blobs_match': True,
            'projected_contract_identical': True,
            'generated_reference_identical': True,
            'source_trace_changes': True,
            'native_export_passes_existing_catalog_to_discovery': observed[0] == catalog,
            'mutant_export_silently_drops_existing_catalog': observed[1] is None,
            'candidate_output_unchanged_in_both_cases': True,
        },
        'qualification': (
            'Actual export function executed from reviewed native/mutated source '
            'with discovery stubbed to isolate forwarding; no signing, publication, '
            'or full runtime qualification. The PR already describes its projection '
            'as partial. This counterexample supports keeping behavioral tests '
            'distinct from generated interface facts; it does not establish a '
            'previously unacknowledged production bug.'),
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.source.resolve(strict=True)), indent=2))
