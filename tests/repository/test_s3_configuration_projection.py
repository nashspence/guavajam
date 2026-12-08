"""The actual S3 schema projects every input rule and preserves semantic locators."""
from dataclasses import replace
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tools"))
from workspace import PROJECTS,CONTRACT_RENDERER_NAME
sys.path.insert(0,str(PROJECTS[CONTRACT_RENDERER_NAME]/"src"))
from guavajam.contracts.s3 import STRUCTURE,OBLIGATIONS
from release_contract import schema,behavior
from native_projection_fixture import assert_projection,assert_stable_change
from release_contract.readable import verify_projection
from a_guavajam_native_contract_gfm_renderer.common import INPUT_SCHEMA
from a_guavajam_native_contract_gfm_renderer.render import write_output


class S3ConfigurationProjectionTests(unittest.TestCase):
    def test_actual_field_rules_defaults_and_secret_annotations_are_citable_and_changed_defaults_require_review(self):
        identity=STRUCTURE["$id"]
        original=schema.read_resources({identity:json.dumps(STRUCTURE)},identity)
        facts=dict(schema.reader_facts(original))
        coordinate=("json-schema",identity,"/properties/S3_ADDRESSING_STYLE","default")
        self.assertEqual({"kind":"text","value":"path"},facts[coordinate])
        self.assertEqual({"kind":"boolean","value":True},
                         facts["json-schema",identity,"/properties/S3_SECRET_ACCESS_KEY","writeOnly"])
        changed=copy.deepcopy(STRUCTURE)
        changed["properties"]["S3_ADDRESSING_STYLE"]["default"]="virtual"
        candidate=schema.read_resources({identity:json.dumps(changed)},identity)
        compared=schema.compare(original,candidate,direction="accepted-input")
        self.assertEqual("review-required",compared["status"])
        self.assertEqual({coordinate},{tuple(item["coordinate"]) for item in compared["changes"]})
        with tempfile.TemporaryDirectory() as directory:
            ledgers=[]
            for number,contract in enumerate((original,candidate)):
                request={"schema":INPUT_SCHEMA,"component":"guavajam","version":"0.1.0","contract":contract}
                output=Path(directory)/str(number)
                ledger=write_output(request,output)
                observed=verify_projection(request,output)
                self.assertEqual(len(facts),observed["native_facts"])
                ledgers.append({tuple(item["coordinate"]):item for item in ledger["facts"]})
            self.assertEqual(set(ledgers[0]),set(ledgers[1]))
            for name in ledgers[0]:
                self.assertEqual((ledgers[0][name]["document"],ledgers[0][name]["anchor"]),
                                 (ledgers[1][name]["document"],ledgers[1][name]["anchor"]))
            self.assertEqual({coordinate},{name for name,item in ledgers[0].items()
                if item["native_sha256"]!=ledgers[1][name]["native_sha256"]})


    def test_all_storage_behavior_facts_have_independent_citable_projection(self):
        assert_projection(self,OBLIGATIONS,facts=25,documents=4)

    def test_changed_credential_bound_preserves_all_other_native_fact_addresses(self):
        before=behavior.read_obligations(OBLIGATIONS)
        changed=dict(OBLIGATIONS);item=changed['storage.s3-credentials']
        changed[item.identifier]=replace(item,parameters=tuple(
            (key,8192 if key=='maximum_file_bytes' else value) for key,value in item.parameters))
        assert_stable_change(self,before,behavior.read_obligations(changed),
                             ('behavior','storage.s3-credentials','parameter','maximum_file_bytes'))


if __name__=="__main__":
    unittest.main()
