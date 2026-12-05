"""Run one package's contracts with workspace-only shared fixture support."""
from pathlib import Path
import argparse
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workspace import ROOT, TESTS

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package', choices=list(TESTS))
    parser.add_argument('--evidence-output',type=Path,help='New external execution record; requires installed distributions')
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT / 'tests/support'))
    suite = unittest.defaultTestLoader.discover(str(TESTS[args.package]))
    if args.evidence_output:
        from importlib import util
        from importlib.metadata import version
        from workspace import MODULES
        from native_test_evidence import execute,source_inputs,write_new
        origin = util.find_spec(MODULES[args.package])
        if origin is None or origin.origin is None or not Path(origin.origin).resolve().is_relative_to(Path(sys.prefix).resolve()):
            parser.exit(1,'Conformance execution requires the selected installed distribution.\n')
        inputs = source_inputs(ROOT,TESTS[args.package],suite)
        record = execute(suite,package=args.package,version=version(args.package),inputs=inputs)
        if source_inputs(ROOT,TESTS[args.package],unittest.defaultTestLoader.discover(str(TESTS[args.package]))) != inputs:
            parser.exit(1,'Conformance test inputs changed during execution.\n')
        write_new(args.evidence_output,record,source_root=ROOT)
        raise SystemExit(not record['passed'])
    raise SystemExit(not unittest.TextTestRunner().run(suite).wasSuccessful())
