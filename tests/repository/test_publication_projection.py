"""Publication promises project into exact native facts and stable citable passages."""
from dataclasses import replace
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tools"))
from workspace import PROJECTS,CONTRACT_RENDERER_NAME
sys.path.insert(0,str(PROJECTS[CONTRACT_RENDERER_NAME]/"src"))
from guavajam.contracts.publication import OBLIGATIONS
from release_contract import behavior,installed
from release_contract.readable import verify_projection
from a_guavajam_native_contract_gfm_renderer.common import INPUT_SCHEMA
from a_guavajam_native_contract_gfm_renderer.render import write_output


class PublicationProjectionTests(unittest.TestCase):
    def test_every_owned_publication_fact_is_in_the_installed_core_input_and_citable_gfm(self):
        _,_,selected=installed.inputs()
        self.assertTrue(OBLIGATIONS.keys()<=selected.keys())
        for identity,item in OBLIGATIONS.items():self.assertIs(item,selected[identity])
        contract=behavior.read_obligations(OBLIGATIONS)
        facts=dict(behavior.reader_facts(contract))
        self.assertEqual(19,len(facts))
        self.assertEqual({"kind":"text","value":"refs/heads/main"},
                         facts["behavior","publication.public-locator","parameter","public_ref"])
        with tempfile.TemporaryDirectory() as directory:
            request={"schema":INPUT_SCHEMA,"component":"guavajam","version":"0.1.0","contract":contract}
            output=Path(directory)/"original";ledger=write_output(request,output)
            checked=verify_projection(request,output)
            self.assertEqual(19,checked["native_facts"]);self.assertEqual(6,checked["documents"])
            self.assertEqual(set(facts),{tuple(item["coordinate"]) for item in ledger["facts"]})

    def test_changed_locator_keeps_semantic_locations_and_requires_explicit_review(self):
        before=behavior.read_obligations(OBLIGATIONS)
        changed=dict(OBLIGATIONS)
        identity="publication.public-locator"
        changed[identity]=replace(changed[identity],parameters=(("public_ref","refs/heads/controlled-inspection"),))
        after=behavior.read_obligations(changed)
        compared=behavior.compare(before,after)
        self.assertEqual("review-required",compared["status"])
        coordinate=("behavior",identity,"parameter","public_ref")
        self.assertEqual({coordinate},{tuple(item["coordinate"]) for item in compared["changes"]})
        with tempfile.TemporaryDirectory() as directory:
            ledgers=[]
            for number,contract in enumerate((before,after)):
                request={"schema":INPUT_SCHEMA,"component":"guavajam","version":"0.1.0","contract":contract}
                output=Path(directory)/str(number);ledger=write_output(request,output)
                verify_projection(request,output)
                ledgers.append({tuple(item["coordinate"]):item for item in ledger["facts"]})
            self.assertEqual(set(ledgers[0]),set(ledgers[1]))
            for key in ledgers[0]:
                self.assertEqual((ledgers[0][key]["document"],ledgers[0][key]["anchor"]),
                                 (ledgers[1][key]["document"],ledgers[1][key]["anchor"]))
            self.assertEqual({coordinate},{key for key,item in ledgers[0].items()
                              if item["native_sha256"]!=ledgers[1][key]["native_sha256"]})


if __name__=="__main__":unittest.main()
