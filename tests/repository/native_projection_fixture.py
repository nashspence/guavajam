"""Shared real GFM fixtures for independent native behavior projection assertions."""
from pathlib import Path
import tempfile

from release_contract import behavior,installed
from release_contract.readable import verify_projection
from a_guavajam_native_contract_gfm_renderer.common import INPUT_SCHEMA
from a_guavajam_native_contract_gfm_renderer.render import write_output


def assert_projection(test,obligations,*,facts,documents):
    _,_,selected=installed.inputs()
    test.assertTrue(obligations.keys()<=selected.keys())
    for identity,item in obligations.items():test.assertIs(item,selected[identity])
    contract=behavior.read_obligations(obligations)
    native=dict(behavior.reader_facts(contract))
    test.assertEqual(facts,len(native))
    with tempfile.TemporaryDirectory() as directory:
        request={"schema":INPUT_SCHEMA,"component":"guavajam","version":"0.1.0","contract":contract}
        output=Path(directory)/"original";ledger=write_output(request,output)
        checked=verify_projection(request,output)
        test.assertEqual(facts,checked["native_facts"]);test.assertEqual(documents,checked["documents"])
        test.assertEqual(set(native),{tuple(item["coordinate"]) for item in ledger["facts"]})
    return native


def assert_stable_change(test,before,after,coordinate):
    comparison=behavior.compare(before,after)
    test.assertEqual("review-required",comparison["status"])
    test.assertEqual({coordinate},{tuple(item["coordinate"]) for item in comparison["changes"]})
    with tempfile.TemporaryDirectory() as directory:
        ledgers=[]
        for number,contract in enumerate((before,after)):
            request={"schema":INPUT_SCHEMA,"component":"guavajam","version":"0.1.0","contract":contract}
            output=Path(directory)/str(number);ledger=write_output(request,output)
            verify_projection(request,output)
            ledgers.append({tuple(item["coordinate"]):item for item in ledger["facts"]})
        test.assertEqual(set(ledgers[0]),set(ledgers[1]))
        for key in ledgers[0]:
            test.assertEqual((ledgers[0][key]["document"],ledgers[0][key]["anchor"]),
                             (ledgers[1][key]["document"],ledgers[1][key]["anchor"]))
        test.assertEqual({coordinate},{key for key,item in ledgers[0].items()
                         if item["native_sha256"]!=ledgers[1][key]["native_sha256"]})
