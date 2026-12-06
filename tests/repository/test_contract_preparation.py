"""A preparation must reconcile physical artifacts, execution custody and readable outputs."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tools"))
from workspace import PROJECTS,CONTRACT_RENDERER_NAME
sys.path.insert(0,str(PROJECTS[CONTRACT_RENDERER_NAME]/"src"))
from contract_binding_fixture import Fixture
from guavajam.contracts.encoding import canonical,digest
from release_contract import preparation,package


class PreparationTests(unittest.TestCase):
    def setUp(self):
        self.root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.fixture=Fixture(self.root)

    def test_binding_keeps_exact_native_normative_artifact_and_generated_identities_without_expanded_facts(self):
        value=self.fixture.prepare()
        self.assertEqual(value,preparation.validate(value))
        self.assertEqual(self.fixture.revision,value["software"]["revision"])
        self.assertEqual(4,len(value["artifacts"]))
        self.assertEqual(digest(canonical(self.fixture.contract)),value["contract"]["native_payload"])
        self.assertEqual(digest(canonical(self.fixture.matrix)),value["matrix_sha256"])
        self.assertEqual(set(self.fixture.projections),set(value["projections"]))
        self.assertTrue(value["generated_files"])
        self.assertEqual("selected-native-subjects",value["qualification_scope"])
        for key in ("facts","obligations","native","executions"):
            self.assertNotIn(key,value)
        self.assertNotIn(str(self.root),canonical(value).decode())

    def test_dirty_source_and_another_exact_commit_even_with_the_same_tree_cannot_qualify(self):
        self.fixture.write("README.md","Uncommitted change.\n")
        with self.assertRaisesRegex(ValueError,"clean software"):self.fixture.prepare()
        self.fixture.git("restore","README.md")
        self.fixture.git("-c","commit.gpgsign=false","commit","--allow-empty","-qm","Another exact source revision")
        with self.assertRaisesRegex(ValueError,"another software revision"):self.fixture.prepare()

    def test_repacked_artifact_cannot_reuse_previous_installed_observations(self):
        wheel=next(self.fixture.artifacts.glob("guavajam*.whl"))
        with zipfile.ZipFile(wheel,"a") as archive:archive.writestr("guavajam/changed.py","changed = True\n")
        with self.assertRaisesRegex(ValueError,"exact selected inventory"):self.fixture.prepare()

    def test_missing_extra_or_symlinked_artifacts_fail_physical_accounting(self):
        for change in ("missing","extra","symlink"):
            wheel=next(self.fixture.artifacts.glob("guavajam*.whl"))
            original=wheel.read_bytes()
            if change=="missing":wheel.unlink()
            if change=="extra":(self.fixture.artifacts/"unowned.txt").write_text("unowned")
            if change=="symlink":
                wheel.unlink();(self.root/"actual-wheel").write_bytes(original);wheel.symlink_to(self.root/"actual-wheel")
            with self.subTest(change=change),self.assertRaises(ValueError):self.fixture.prepare()
            if wheel.is_symlink():wheel.unlink()
            if not wheel.exists():wheel.write_bytes(original)
            if (self.fixture.artifacts/"unowned.txt").exists():(self.fixture.artifacts/"unowned.txt").unlink()

    def test_deleted_native_payload_and_a_self_rehashed_substitution_do_not_qualify(self):
        path=self.fixture.bundle/"CONTRACT.json";raw=path.read_bytes();path.unlink()
        with self.assertRaises(ValueError):self.fixture.prepare()
        path.write_bytes(raw)
        value=copy.deepcopy(self.fixture.contract)
        value["components"]["guavajam"]["version"]="0.1.1"
        path.write_bytes(canonical(value))
        matrix=copy.deepcopy(self.fixture.matrix)
        matrix["native_observations"]["sha256"]=digest(canonical(value))
        matrix["native_observations"]["components"]["guavajam"]["sha256"]=digest(canonical(value["components"]["guavajam"]))
        (self.fixture.bundle/"MATRIX.json").write_bytes(canonical(matrix))
        with self.assertRaisesRegex(ValueError,"applicability"):self.fixture.prepare()

    def test_self_rehashed_semantic_payload_substitution_requires_a_matching_fresh_installed_readout(self):
        value=copy.deepcopy(self.fixture.contract)
        native=value["components"]["guavajam"]["native"][0]
        native["description"]["value"]="A substituted operating promise."
        (self.fixture.bundle/"CONTRACT.json").write_bytes(canonical(value))
        matrix=copy.deepcopy(self.fixture.matrix)
        matrix["native_observations"]["sha256"]=digest(canonical(value))
        matrix["native_observations"]["components"]["guavajam"]["sha256"]=digest(canonical(value["components"]["guavajam"]))
        (self.fixture.bundle/"MATRIX.json").write_bytes(canonical(matrix))
        with self.assertRaisesRegex(ValueError,"fresh installed native observation"):self.fixture.prepare()

    def test_missing_extra_and_stale_projection_selections_fail(self):
        for values in ({},self.fixture.projections|{"a"*64:next(iter(self.fixture.projections.values()))},
                       {"a"*64:next(iter(self.fixture.projections.values()))}):
            with self.subTest(keys=list(values)),self.assertRaisesRegex(ValueError,"native projections"):
                self.fixture.prepare(projections=values)

    def test_generated_file_mutation_extra_file_and_changed_tools_cannot_be_rehashed_into_qualification(self):
        output=next(iter(self.fixture.projections.values()))
        ledger=json.loads((output/"RENDERING.json").read_bytes())
        file=output/next(iter(ledger["files"]))
        original=file.read_bytes()
        file.write_bytes(original+b"\nUnowned text.\n")
        with self.assertRaises(ValueError):self.fixture.prepare()
        file.write_bytes(original)
        self.fixture.write("tools/check_new.py","# New trusted verifier input.\n")
        self.fixture.git("add",".")
        self.fixture.git("-c","commit.gpgsign=false","commit","-qm","Changed verifier inputs")
        with self.assertRaisesRegex(ValueError,"matrix"):self.fixture.prepare(revision=self.fixture.git("rev-parse","HEAD"))

    def test_source_mutation_during_independent_projection_verification_is_rejected(self):
        verify=preparation.verify_projection
        def mutate(*args,**kwargs):
            result=verify(*args,**kwargs)
            self.fixture.write("README.md","Source changed during qualification.\n")
            return result
        with patch.object(preparation,"verify_projection",side_effect=mutate):
            with self.assertRaisesRegex(ValueError,"clean software"):self.fixture.prepare()

    def test_schema_scope_missing_identities_and_expanded_fact_tree_are_not_accepted_as_bindings(self):
        original=self.fixture.prepare()
        for mutate in (
            lambda v:v.update(qualification_scope="complete-release"),
            lambda v:v.update(facts={"copied":"payload"}),
            lambda v:v["software"].update(revision="main"),
            lambda v:v["contract"].pop("normative"),
            lambda v:v["generated_files"].update({"../escape.md":"a"*64}),
            lambda v:v["projections"][next(iter(v["projections"]))].update(native_facts=True),
            lambda v:v["artifacts"][next(iter(v["artifacts"]))].update(sha256="latest"),
        ):
            value=copy.deepcopy(original);mutate(value)
            with self.subTest(value=list(value)),self.assertRaises(ValueError):preparation.validate(value)
