"""Retained execution evidence cannot be paired with another artifact or source set."""
import copy
import io
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tools"))
from guavajam.contracts.encoding import PROFILE,canonical,digest
from native_test_evidence import execute
from release_contract.evidence import CATALOG_BINDINGS,catalog_observations,verify_matrix


def fixture():
    inventory={
        "guavajam.whl":{"component":"guavajam","version":"0.1.0","format":"wheel","sha256":"a"*64},
        "guavajam.tar.gz":{"component":"guavajam","version":"0.1.0","format":"sdist","sha256":"b"*64},
        "consumer.whl":{"component":"consumer","version":"0.1.0","format":"wheel","sha256":"c"*64},
        "consumer.tar.gz":{"component":"consumer","version":"0.1.0","format":"sdist","sha256":"d"*64},
    }
    sources={name:{"tests/original.py":"e"*64} for name in ("guavajam","consumer")}
    tools={"tools/check_artifacts.py":"f"*64}
    executions={}
    for name in sources:
        ids=sorted({test for tests in CATALOG_BINDINGS.values() for test in tests}) if name=="guavajam" else ["original.consumer.test_value"]
        cases=[]
        for identity in ids:
            case=unittest.FunctionTestCase(lambda:None);case.id=lambda identity=identity:identity
            cases.append(case)
        record=execute(unittest.TestSuite(cases),package=name,version="0.1.0",inputs=sources[name],stream=io.StringIO())
        item={"installed":["guavajam.whl"] + (["consumer.whl"] if name=="consumer" else []),
              "sdist_content_parity":"passed","installed_smoke":"passed","test_execution":record}
        if name=="guavajam":
            item["catalog_observations"]=catalog_observations(record,version="0.1.0")
        executions[name]=item
    return {"schema":"guavajam.artifact-matrix-evidence.v1","encoding":PROFILE,
            "qualification_scope":"isolated-distributions","artifacts":inventory,
            "artifact_set_sha256":digest(canonical(inventory)),"tool_inputs":tools,"executions":executions}


class ArtifactEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.value=fixture()
        self.inventory=copy.deepcopy(self.value["artifacts"])
        self.sources={name:copy.deepcopy(item["test_execution"]["source_inputs"])
                      for name,item in self.value["executions"].items()}
        self.tools=copy.deepcopy(self.value["tool_inputs"])

    def verify(self,value):
        return verify_matrix(value,inventory=self.inventory,required_components={"guavajam","consumer"},
                             expected_sources=self.sources,expected_tools=self.tools)

    def test_scoped_matrix_binds_actual_observations_to_selected_artifact_and_source_identities(self):
        self.assertIs(self.value,self.verify(self.value))
        self.assertEqual("isolated-distributions",self.value["qualification_scope"])
        self.assertEqual(9,len(self.value["executions"]["guavajam"]["catalog_observations"]["obligations"]))

    def test_another_artifact_cannot_reuse_evidence_even_with_a_rehashed_inventory(self):
        self.value["artifacts"]["consumer.whl"]["sha256"]="0"*64
        self.value["artifact_set_sha256"]=digest(canonical(self.value["artifacts"]))
        with self.assertRaisesRegex(ValueError,"exact selected inventory"):self.verify(self.value)

    def test_missing_extra_or_different_installed_selection_is_rejected(self):
        for selected in ([],["consumer.whl"],["guavajam.whl","consumer.whl","other.whl"],
                         ["guavajam.whl","consumer.whl","consumer.whl"]):
            changed=copy.deepcopy(self.value);changed["executions"]["consumer"]["installed"]=selected
            with self.subTest(selected=selected),self.assertRaises(ValueError):self.verify(changed)

    def test_missing_or_unowned_required_distribution_execution_is_rejected(self):
        for name in ("omit","unowned"):
            changed=copy.deepcopy(self.value)
            if name=="omit":changed["executions"].pop("consumer")
            else:changed["executions"]["unowned"]=copy.deepcopy(changed["executions"]["consumer"])
            with self.subTest(change=name),self.assertRaises(ValueError):self.verify(changed)

    def test_failed_not_executed_or_unsupported_required_observations_cannot_be_relabelled_passed(self):
        for status in ("failed","not-executed","unsupported"):
            changed=copy.deepcopy(self.value);record=changed["executions"]["consumer"]["test_execution"]
            record["tests"][next(iter(record["tests"]))]=status;record["passed"]=True
            with self.subTest(status=status),self.assertRaises(ValueError):self.verify(changed)

    def test_changed_test_or_verifier_sources_cannot_reuse_previous_observations(self):
        for field in ("test","tool"):
            changed=copy.deepcopy(self.value)
            if field=="test":changed["executions"]["consumer"]["test_execution"]["source_inputs"]["tests/original.py"]="0"*64
            else:changed["tool_inputs"]["tools/check_artifacts.py"]="0"*64
            with self.subTest(field=field),self.assertRaises(ValueError):self.verify(changed)

    def test_catalog_bindings_cannot_be_removed_or_replaced_by_another_passed_test(self):
        changed=copy.deepcopy(self.value);item=changed["executions"]["guavajam"]
        record=item["test_execution"];record["tests"].pop(next(iter(record["tests"])))
        record["tests"]["irrelevant.original.test_pass"]="passed"
        with self.assertRaises(ValueError):self.verify(changed)
        changed=copy.deepcopy(self.value);changed["executions"]["guavajam"]["catalog_observations"]["obligations"].pop("catalog.calendar")
        with self.assertRaises(ValueError):self.verify(changed)

    def test_an_isolation_matrix_is_not_a_complete_release_or_release_authorization(self):
        for mutate in (
            lambda value:value.update(qualification_scope="complete-release"),
            lambda value:value.update(release_authorized=True),
            lambda value:value["executions"]["consumer"].update(installed_smoke="not-executed"),
            lambda value:value["executions"]["consumer"]["test_execution"].update(version="0.1.1")):
            changed=copy.deepcopy(self.value);mutate(changed)
            with self.assertRaises(ValueError):self.verify(changed)
