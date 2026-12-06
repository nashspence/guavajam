"""Joined native custody never collapses distinct owners or their isolated observations."""
import copy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tools"))
from workspace import PROJECTS,CONTRACT_RENDERER_NAME
sys.path.insert(0,str(PROJECTS[CONTRACT_RENDERER_NAME]/"src"))
from guavajam.contracts.encoding import canonical,digest
from release_contract import package
from release_contract.evidence import native_observation,read_bundle,verify_matrix
from contract_binding_fixture import Fixture
from test_contract_package import original,envelope,SCOPE


class NativeCompositionTests(unittest.TestCase):
    def inputs(self):
        return {"example":original(),"other":[envelope(original()[0]["contract"],"other")]}

    def test_separate_owners_compose_into_one_order_independent_payload_without_evidence_copies(self):
        values=self.inputs()
        joined=package.join(values,scope=SCOPE,components={"example","other"})
        self.assertEqual(package.prepare([*values["example"],*values["other"]],scope=SCOPE),joined)
        self.assertEqual(joined,package.join(dict(reversed(list(values.items()))),scope=SCOPE,
                                           components={"example","other"}))
        self.assertEqual({"example","other"},set(joined["components"]))
        self.assertNotIn("observations",joined)
        values["other"][0]["contract"]["description"]["value"]="A later external mutation."
        self.assertNotIn(b"later external mutation",canonical(joined))

    def test_missing_extra_empty_foreign_and_duplicate_native_inputs_cannot_claim_composition(self):
        original_values=self.inputs()
        variants=[
            {"example":original_values["example"]},
            original_values|{"unowned":original_values["other"]},
            original_values|{"other":[]},
            original_values|{"other":original_values["example"]},
            original_values|{"other":original_values["other"]*2},
        ]
        for values in variants:
            with self.subTest(owners=list(values)),self.assertRaises(ValueError):
                package.join(values,scope=SCOPE,components={"example","other"})


class JoinedNativeCustodyTests(unittest.TestCase):
    def setUp(self):
        self.root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.fixture=Fixture(self.root)

    def retain(self,contract,matrix):
        (self.fixture.bundle/"CONTRACT.json").write_bytes(canonical(contract))
        (self.fixture.bundle/"MATRIX.json").write_bytes(canonical(matrix))

    def test_whole_payload_and_each_component_digest_must_match_the_one_retained_payload(self):
        original=self.fixture.matrix
        for fault in ("whole","component","omitted","swapped","changed"):
            matrix=copy.deepcopy(original);contract=copy.deepcopy(self.fixture.contract)
            records=matrix["native_observations"]["components"]
            if fault=="whole":matrix["native_observations"]["sha256"]="0"*64
            elif fault=="component":records[CONTRACT_RENDERER_NAME]["sha256"]="0"*64
            elif fault=="omitted":records.pop(CONTRACT_RENDERER_NAME)
            elif fault=="swapped":
                records["guavajam"]["sha256"],records[CONTRACT_RENDERER_NAME]["sha256"]=(
                    records[CONTRACT_RENDERER_NAME]["sha256"],records["guavajam"]["sha256"])
            else:
                contract["components"][CONTRACT_RENDERER_NAME]["native"][0]["description"]["value"]="Substituted."
                matrix["native_observations"]["sha256"]=digest(canonical(contract))
            self.retain(contract,matrix)
            with self.subTest(fault=fault),self.assertRaises(ValueError):read_bundle(self.fixture.bundle)

    def test_native_observation_cannot_choose_another_observer_or_join_runtime_environments(self):
        original=self.fixture.matrix
        for fault in ("observer","installed","extra"):
            matrix=copy.deepcopy(original)
            record=matrix["native_observations"]["components"][CONTRACT_RENDERER_NAME]
            if fault=="observer":record["observer"]="guavajam"
            elif fault=="installed":record["installed"]=matrix["executions"]["guavajam"]["installed"]
            else:record["installed"]=[*record["installed"],"unrelated-consumer.whl"]
            sources={name:item["test_execution"]["source_inputs"] for name,item in matrix["executions"].items()}
            with self.subTest(fault=fault),self.assertRaisesRegex(ValueError,"runtime matrix"):
                verify_matrix(matrix,inventory=original["artifacts"],required_components=set(sources),
                    expected_sources=sources,expected_tools=original["tool_inputs"],
                    expected_observations=matrix["native_observations"],expected_requirements=original["requirements"])

    def test_rehashed_omitted_native_owner_does_not_cover_its_prepared_wheel(self):
        contract=copy.deepcopy(self.fixture.contract);contract["components"].pop(CONTRACT_RENDERER_NAME)
        matrix=copy.deepcopy(self.fixture.matrix)
        matrix["native_observations"]=native_observation(contract,matrix["artifacts"])
        self.retain(contract,matrix)
        with self.assertRaisesRegex(ValueError,"every prepared Python component"):self.fixture.prepare()

    def test_rehashed_optional_promises_still_require_the_independent_fresh_installed_readout(self):
        contract=copy.deepcopy(self.fixture.contract)
        contract["components"][CONTRACT_RENDERER_NAME]["native"][0]["description"]["value"]="An unobserved promise."
        matrix=copy.deepcopy(self.fixture.matrix)
        matrix["native_observations"]=native_observation(contract,matrix["artifacts"])
        self.retain(contract,matrix)
        with self.assertRaisesRegex(ValueError,"fresh installed native observation"):self.fixture.prepare()


if __name__=="__main__":
    unittest.main()
