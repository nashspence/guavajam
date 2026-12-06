"""Retained execution evidence cannot be paired with another artifact or source set."""
import copy
import io
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tools"))
from guavajam.contracts.encoding import PROFILE,canonical,digest
from native_test_evidence import execute,write_bundle
from release_contract.evidence import CATALOG_BINDINGS,catalog_observations,verify_matrix,read_bundle,ORIGIN_BINDINGS,origin_observations,native_observation,DISPATCH_BINDINGS,dispatch_observations,S3_BINDINGS,s3_configuration_observations,PUBLICATION_BINDINGS,publication_observations,SOURCE_BINDINGS,source_observations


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
        ids=sorted({test for tests in (CATALOG_BINDINGS|S3_BINDINGS|PUBLICATION_BINDINGS|SOURCE_BINDINGS).values() for test in tests}) if name=="guavajam" else ["original.consumer.test_value"]
        cases=[]
        for identity in ids:
            case=unittest.FunctionTestCase(lambda:None);case.id=lambda identity=identity:identity
            cases.append(case)
        record=execute(unittest.TestSuite(cases),package=name,version="0.1.0",inputs=sources[name],stream=io.StringIO())
        item={"installed":["guavajam.whl"] + (["consumer.whl"] if name=="consumer" else []),
              "sdist_content_parity":"passed","installed_smoke":"passed","test_execution":record}
        if name=="guavajam":
            item["catalog_observations"]=catalog_observations(record,version="0.1.0")
            item["s3_configuration_observations"]=s3_configuration_observations(record,version="0.1.0")
            item["publication_observations"]=publication_observations(record,version="0.1.0")
            item["source_observations"]=source_observations(record,version="0.1.0")
        executions[name]=item
    return {"schema":"guavajam.artifact-matrix-evidence.v1","encoding":PROFILE,
            "qualification_scope":"isolated-distributions","artifacts":inventory,
            "artifact_set_sha256":digest(canonical(inventory)),"tool_inputs":tools,"native_observations":{},"executions":executions}


class ArtifactEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.value=fixture()
        self.inventory=copy.deepcopy(self.value["artifacts"])
        self.sources={name:copy.deepcopy(item["test_execution"]["source_inputs"])
                      for name,item in self.value["executions"].items()}
        self.tools=copy.deepcopy(self.value["tool_inputs"])

    def verify(self,value):
        return verify_matrix(value,inventory=self.inventory,required_components={"guavajam","consumer"},
                             expected_sources=self.sources,expected_tools=self.tools,expected_observations=getattr(self,'observations',{}))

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

    def renderer_observation(self):
        name="a-guavajam-native-contract-gfm-renderer"
        wheel="renderer.whl"
        self.value["artifacts"][wheel]={"component":name,"version":"0.1.0","format":"wheel","sha256":"1"*64}
        item=copy.deepcopy(self.value["executions"]["consumer"])
        item["installed"]=["guavajam.whl",wheel]
        item["test_execution"]["package"]=name
        self.value["executions"][name]=item
        self.native_payload={"schema":"original.native-fixture.v1","components":{
            owner:{"version":"0.1.0","native":[{"original":"fixture"}]} for owner in ("guavajam",name)}}
        self.value["native_observations"]=native_observation(self.native_payload,self.value["artifacts"])
        self.value["artifact_set_sha256"]=digest(canonical(self.value["artifacts"]))
        self.inventory=copy.deepcopy(self.value["artifacts"])
        self.sources[name]=copy.deepcopy(item["test_execution"]["source_inputs"])
        self.observations=copy.deepcopy(self.value["native_observations"])
        return name

    def test_source_contracts_require_exact_owned_bindings_and_executed_parser_evidence(self):
        from guavajam.contracts.source import OBLIGATIONS
        self.assertEqual(OBLIGATIONS.keys(),SOURCE_BINDINGS.keys())
        observed=source_observations(self.value["executions"]["guavajam"]["test_execution"],version="0.1.0")
        self.assertEqual(set(OBLIGATIONS),set(observed["obligations"]))
        selected=SOURCE_BINDINGS["source.abstract"][0]
        for fault in ("missing-test","not-executed","missing-record","stale-record"):
            changed=copy.deepcopy(self.value);execution=changed["executions"]["guavajam"]
            if fault=="missing-test":
                execution["test_execution"]["tests"].pop(selected)
                execution["test_execution"]["tests"]["original.unrelated.test_pass"]="passed"
            elif fault=="not-executed":execution["test_execution"]["tests"][selected]="not-executed"
            elif fault=="missing-record":del execution["source_observations"]
            else:execution["source_observations"]["obligations"].clear()
            with self.subTest(fault=fault),self.assertRaises(ValueError):self.verify(changed)

    def test_publication_requires_exact_owned_bindings_and_executed_history_evidence(self):
        from guavajam.contracts.publication import OBLIGATIONS
        self.assertEqual(OBLIGATIONS.keys(),PUBLICATION_BINDINGS.keys())
        observed=publication_observations(self.value["executions"]["guavajam"]["test_execution"],version="0.1.0")
        self.assertEqual(set(OBLIGATIONS),set(observed["obligations"]))
        selected=PUBLICATION_BINDINGS["publication.public-locator"][0]
        for fault in ("missing-test","not-executed","missing-record","stale-record"):
            changed=copy.deepcopy(self.value);execution=changed["executions"]["guavajam"]
            if fault=="missing-test":
                execution["test_execution"]["tests"].pop(selected)
                execution["test_execution"]["tests"]["original.unrelated.test_pass"]="passed"
            elif fault=="not-executed":execution["test_execution"]["tests"][selected]="not-executed"
            elif fault=="missing-record":del execution["publication_observations"]
            else:execution["publication_observations"]["obligations"].clear()
            with self.subTest(fault=fault),self.assertRaises(ValueError):self.verify(changed)

    def test_s3_configuration_requires_every_reviewed_test_and_exact_matrix_observations(self):
        from guavajam.contracts.s3 import OBLIGATIONS
        self.assertEqual(OBLIGATIONS.keys(),S3_BINDINGS.keys())
        observed=s3_configuration_observations(self.value["executions"]["guavajam"]["test_execution"],version="0.1.0")
        self.assertEqual(set(S3_BINDINGS),set(observed["obligations"]))
        selected=next(iter(next(iter(S3_BINDINGS.values()))))
        for fault in ("missing-test","not-executed","missing-record","stale-record"):
            changed=copy.deepcopy(self.value);execution=changed["executions"]["guavajam"]
            if fault=="missing-test":
                execution["test_execution"]["tests"].pop(selected)
                execution["test_execution"]["tests"]["original.unrelated.test_pass"]="passed"
            elif fault=="not-executed":execution["test_execution"]["tests"][selected]="not-executed"
            elif fault=="missing-record":del execution["s3_configuration_observations"]
            else:execution["s3_configuration_observations"]["obligations"].clear()
            with self.subTest(fault=fault),self.assertRaises(ValueError):self.verify(changed)

    def test_origin_converter_evidence_requires_every_reviewed_test_and_exact_execution_identity(self):
        from workspace import GENERATOR_NAME
        cases=[]
        for identity in sorted({test for tests in ORIGIN_BINDINGS.values() for test in tests}):
            case=unittest.FunctionTestCase(lambda:None);case.id=lambda identity=identity:identity
            cases.append(case)
        record=execute(unittest.TestSuite(cases),package=GENERATOR_NAME,version="0.1.0",
                       inputs={"tests/original.py":"a"*64},stream=io.StringIO())
        observation=origin_observations(record,version="0.1.0")
        self.assertEqual("presentation-origin-behavior-observations",observation["qualification_scope"])
        self.assertEqual(set(ORIGIN_BINDINGS),set(observation["obligations"]))
        for fault in ("missing","failed","not-executed","package","version"):
            changed=copy.deepcopy(record)
            first=next(iter(changed["tests"]))
            if fault=="missing":
                changed["tests"].pop(first);changed["tests"]["original.unrelated.test_pass"]="passed"
            elif fault in {"failed","not-executed"}:changed["tests"][first]=fault
            else:changed[fault]="another-runtime"
            with self.subTest(fault=fault),self.assertRaises(ValueError):origin_observations(changed,version="0.1.0")

    def test_dispatch_observation_requires_all_actual_routes_and_default_boundary_tests(self):
        from workspace import GENERATOR_NAME
        cases=[]
        for identity in sorted({test for tests in DISPATCH_BINDINGS.values() for test in tests}):
            case=unittest.FunctionTestCase(lambda:None);case.id=lambda identity=identity:identity;cases.append(case)
        record=execute(unittest.TestSuite(cases),package=GENERATOR_NAME,version="0.1.0",
            inputs={"tests/original.py":"a"*64},stream=io.StringIO())
        observed=dispatch_observations(record,version="0.1.0")
        self.assertEqual(set(DISPATCH_BINDINGS),set(observed["obligations"]))
        for fault in ("missing","not-executed","failed"):
            changed=copy.deepcopy(record);first=next(iter(changed["tests"]))
            if fault=="missing":
                changed["tests"].pop(first);changed["tests"]["irrelevant.original.test_pass"]="passed"
            else:changed["tests"][first]=fault
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                dispatch_observations(changed,version="0.1.0")

    def test_generator_matrix_requires_the_bound_origin_observations(self):
        from workspace import GENERATOR_NAME
        value=copy.deepcopy(self.value)
        old=value["executions"].pop("consumer")
        ids=sorted({test for tests in (ORIGIN_BINDINGS|DISPATCH_BINDINGS).values() for test in tests})
        cases=[]
        for identity in ids:
            case=unittest.FunctionTestCase(lambda:None);case.id=lambda identity=identity:identity;cases.append(case)
        old["test_execution"]=execute(unittest.TestSuite(cases),package=GENERATOR_NAME,version="0.1.0",
            inputs={"tests/original.py":"e"*64},stream=io.StringIO())
        old["origin_observations"]=origin_observations(old["test_execution"],version="0.1.0")
        old["dispatch_observations"]=dispatch_observations(old["test_execution"],version="0.1.0")
        value["executions"][GENERATOR_NAME]=old
        for item in value["artifacts"].values():
            if item["component"]=="consumer":item["component"]=GENERATOR_NAME
        value["artifact_set_sha256"]=digest(canonical(value["artifacts"]))
        sources={"guavajam":self.sources["guavajam"],GENERATOR_NAME:old["test_execution"]["source_inputs"]}
        def verify(candidate):
            return verify_matrix(candidate,inventory=value["artifacts"],required_components={"guavajam",GENERATOR_NAME},
                                 expected_sources=sources,expected_tools=self.tools,expected_observations={})
        verify(value)
        changed=copy.deepcopy(value);del changed["executions"][GENERATOR_NAME]["origin_observations"]
        with self.assertRaises(ValueError):verify(changed)
        changed=copy.deepcopy(value)
        changed["executions"][GENERATOR_NAME]["origin_observations"]["obligations"].clear()
        with self.assertRaises(ValueError):verify(changed)
        for fault in ("missing","stale"):
            changed=copy.deepcopy(value)
            if fault=="missing":del changed["executions"][GENERATOR_NAME]["dispatch_observations"]
            else:changed["executions"][GENERATOR_NAME]["dispatch_observations"]["obligations"].clear()
            with self.subTest(fault=fault),self.assertRaises(ValueError):verify(changed)

    def test_native_payload_observation_requires_its_exact_executed_runtime_matrix(self):
        name=self.renderer_observation()
        verify_matrix(self.value,inventory=self.inventory,required_components=set(self.value["executions"]),
            expected_sources=self.sources,expected_tools=self.tools,expected_observations=self.observations)
        for field,value in (("sha256","3"*64),("observer","consumer"),("installed",["consumer.whl"])):
            changed=copy.deepcopy(self.value);changed["native_observations"]["components"]["guavajam"][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):
                verify_matrix(changed,inventory=self.inventory,required_components=set(self.value["executions"]),
                    expected_sources=self.sources,expected_tools=self.tools,expected_observations=self.observations)

    def test_native_observation_cannot_claim_an_unexecuted_optional_environment(self):
        self.value["native_observations"]={"sha256":"2"*64,"components":{
            "guavajam":{"sha256":"2"*64,"observer":"consumer","installed":["consumer.whl"]}}}
        with self.assertRaises(ValueError):
            verify_matrix(self.value,inventory=self.inventory,required_components=set(self.value["executions"]),
                expected_sources=self.sources,expected_tools=self.tools,expected_observations=self.value["native_observations"])

    def test_retained_bundle_keeps_the_exact_native_bytes_and_rejects_substitution(self):
        self.renderer_observation()
        contract=copy.deepcopy(self.native_payload)
        contract["components"]["guavajam"]["native"]=[{"bound":10}]
        self.value["native_observations"]=native_observation(contract,self.inventory)
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);software=root/"software";software.mkdir()
            bundle=root/"evidence"
            write_bundle(bundle,{"MATRIX.json":self.value,"CONTRACT.json":contract},source_root=software)
            self.assertEqual((self.value,contract),read_bundle(bundle))
            self.assertEqual(0o700,bundle.stat().st_mode & 0o777)
            self.assertEqual(0o600,(bundle/"CONTRACT.json").stat().st_mode & 0o777)
            contract["components"]["guavajam"]["native"]=[{"bound":20}]
            (bundle/"CONTRACT.json").write_bytes(canonical(contract))
            with self.assertRaisesRegex(ValueError,"installed native observation"):read_bundle(bundle)

    def test_missing_extra_or_symlinked_retained_payloads_are_not_custody(self):
        self.renderer_observation();contract=self.native_payload
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);software=root/"software";software.mkdir()
            for change in ("missing","extra","symlink"):
                bundle=root/change
                write_bundle(bundle,{"MATRIX.json":self.value,"CONTRACT.json":contract},source_root=software)
                if change=="missing":(bundle/"CONTRACT.json").unlink()
                if change=="extra":(bundle/"unowned").write_text("unowned")
                if change=="symlink":
                    (bundle/"CONTRACT.json").rename(root/"actual-contract")
                    (bundle/"CONTRACT.json").symlink_to(root/"actual-contract")
                with self.subTest(change=change),self.assertRaises(ValueError):read_bundle(bundle)

    def test_failed_bundle_write_never_publishes_a_partial_set_or_overwrites_existing_custody(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);software=root/"software";software.mkdir()
            output=root/"evidence"
            with self.assertRaises(ValueError):
                write_bundle(output,{"FIRST.json":{"passed":True},"INVALID.json":{"unsupported":object()}},source_root=software)
            self.assertFalse(output.exists())
            self.assertFalse(output.with_name(output.name+".writing").exists())
            write_bundle(output,{"MATRIX.json":self.value},source_root=software)
            before=(output/"MATRIX.json").read_bytes()
            with self.assertRaises(ValueError):write_bundle(output,{"MATRIX.json":{}},source_root=software)
            self.assertEqual(before,(output/"MATRIX.json").read_bytes())
            self.assertEqual((self.value,None),read_bundle(output))

    def test_an_isolation_matrix_is_not_a_complete_release_or_release_authorization(self):
        for mutate in (
            lambda value:value.update(qualification_scope="complete-release"),
            lambda value:value.update(release_authorized=True),
            lambda value:value["executions"]["consumer"].update(installed_smoke="not-executed"),
            lambda value:value["executions"]["consumer"]["test_execution"].update(version="0.1.1")):
            changed=copy.deepcopy(self.value);mutate(changed)
            with self.assertRaises(ValueError):self.verify(changed)
