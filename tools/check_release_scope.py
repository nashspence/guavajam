"""Check native packaging ownership and, optionally, a complete artifact directory."""
import argparse
import json
from pathlib import Path
from release_contract.scope import load_scope, discover_packaging, reconcile_source
from release_contract.artifacts import discover_artifact_directory, reconcile_artifacts

ROOT = Path(__file__).resolve().parents[1]


def check(root=ROOT, artifacts=None):
    scope = load_scope(root)
    candidates = discover_packaging(root)
    reconcile_source(scope, candidates)
    count, markers = None, []
    if artifacts is not None:
        records, markers = discover_artifact_directory(artifacts)
        reconcile_artifacts(scope, candidates, records)
        count = len(records)
    return {"packaging_accounted": True, "components": len(scope.components),
            "native_manifests": len(candidates), "artifacts": count,
            "qualification_scope": "packaging-only", "build_markers": markers}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", type=Path, help="Complete directory of prepared distribution files")
    parser.add_argument("--python-matrix", action="store_true", help="Emit accounted Python component names for CI")
    args = parser.parse_args()
    result = check(artifacts=args.artifacts)
    if args.python_matrix:
        result = [c.name for c in load_scope(ROOT).components if c.kind == 'python']
    print(json.dumps(result, sort_keys=True))
