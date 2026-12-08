"""Conformance observes actual execution and never accepts references or skipped work."""
import copy
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tools"))
from guavajam.contracts.encoding import canonical,digest
from native_test_evidence import execute,require_execution,source_inputs,write_new
from release_contract.evidence import behavior_observations

INPUTS={"tests/original.py":"a"*64}


def observed(case):
    return execute(unittest.TestSuite([case]),package="guavajam",version="0.1.0",inputs=INPUTS,stream=io.StringIO())


class ExecutionEvidenceTests(unittest.TestCase):
    def test_pass_is_an_executed_observation_with_source_and_environment_identity(self):
        ran=[]
        class Original(unittest.TestCase):
            def runTest(self): ran.append("executed")
        case=Original();record=observed(case)
        self.assertEqual(["executed"],ran)
        self.assertEqual({case.id():"passed"},record["tests"])
        self.assertEqual(1,record["tests_run"])
        self.assertTrue(record["passed"])
        self.assertIs(record,require_execution(record,required={case.id()},package="guavajam",version="0.1.0"))

    def test_skipped_and_expected_failure_tests_cannot_qualify_required_conformance(self):
        class Skipped(unittest.TestCase):
            @unittest.skip("a fixture limitation")
            def runTest(self): raise AssertionError("must not run")
        class Unsupported(unittest.TestCase):
            @unittest.expectedFailure
            def runTest(self): self.fail("known unsupported fixture")
        for case,status in ((Skipped(),"not-executed"),(Unsupported(),"unsupported")):
            record=observed(case)
            self.assertEqual(status,record["tests"][case.id()])
            self.assertFalse(record["passed"])
            record["passed"]=True
            with self.assertRaises(ValueError):
                require_execution(record,required={case.id()},package="guavajam",version="0.1.0")

    def test_setup_failure_leaves_required_tests_unexecuted_and_retains_the_failure(self):
        class Unready(unittest.TestCase):
            @classmethod
            def setUpClass(cls): raise RuntimeError("fixture setup failed")
            def runTest(self): raise AssertionError("must not run")
        case=Unready();record=observed(case)
        self.assertEqual("not-executed",record["tests"][case.id()])
        self.assertEqual(0,record["tests_run"])
        self.assertTrue(record["unexpected"])
        self.assertFalse(record["passed"])

    def test_failing_subtest_and_unexpected_success_never_become_passes(self):
        class Subtests(unittest.TestCase):
            def runTest(self):
                for n in (1,2):
                    with self.subTest(n=n):self.assertEqual(n,1)
        class Surprise(unittest.TestCase):
            @unittest.expectedFailure
            def runTest(self):pass
        for case in (Subtests(),Surprise()):
            record=observed(case)
            self.assertEqual("failed",record["tests"][case.id()])
            self.assertFalse(record["passed"])

    def test_empty_or_duplicate_discovery_is_rejected_before_running_anything(self):
        ran=[]
        case=unittest.FunctionTestCase(lambda:ran.append(True))
        for suite in (unittest.TestSuite(),unittest.TestSuite([case,case])):
            with self.assertRaises(ValueError):
                execute(suite,package="guavajam",version="0.1.0",inputs=INPUTS,stream=io.StringIO())
        self.assertEqual([],ran)

    def test_a_name_reference_or_forged_pass_flag_does_not_replace_a_required_observation(self):
        case=unittest.FunctionTestCase(lambda:None)
        base=observed(case)
        changes=[
            lambda v:v.update(tests={case.id():"not-executed"}),
            lambda v:v.update(tests={case.id():"unsupported"}),
            lambda v:v.update(tests={case.id():"failed"}),
            lambda v:v.update(tests={}),
            lambda v:v.update(tests_run=0),
            lambda v:v.update(unexpected={"setup":"failed"}),
            lambda v:v.update(environment={}),
            lambda v:v.update(source_inputs={"test":"not a hash"}),
            lambda v:v.update(version="0.1.1"),
            lambda v:v.update(package="other"),
            lambda v:v.update(source_references=["a test name"]),
        ]
        for index,change in enumerate(changes):
            value=copy.deepcopy(base);change(value)
            with self.subTest(change=index),self.assertRaises(ValueError):
                require_execution(value,required={case.id()},package="guavajam",version="0.1.0")
        with self.assertRaisesRegex(ValueError,"no executed"):
            require_execution(base,required={"missing.test"},package="guavajam",version="0.1.0")

    def test_explicit_binding_requires_actual_required_test_observations(self):
        ids=["test_original.Original.test_first","test_original.Original.test_second"]
        families={"fixture":{"qualification_scope":"fixture-observations",
                  "obligations":{"fixture.bound":ids}}}
        cases=[]
        for identity in ids:
            case=unittest.FunctionTestCase(lambda:None)
            case.id=lambda identity=identity:identity
            cases.append(case)
        record=execute(unittest.TestSuite(cases),package="guavajam",version="0.1.0",inputs=INPUTS,stream=io.StringIO())
        result=behavior_observations(record,component="guavajam",version="0.1.0",families=families)
        self.assertEqual("fixture-observations",result["fixture"]["qualification_scope"])
        self.assertEqual({"fixture.bound"},result["fixture"]["obligations"].keys())
        changed=copy.deepcopy(record);changed["tests"].pop(ids[0]);changed["tests_run"]-=1
        with self.assertRaises(ValueError):
            behavior_observations(changed,component="guavajam",version="0.1.0",families=families)

    def test_source_inventory_rejects_untracked_tests_and_tracks_helper_changes_separately(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);tests=root/"tests/original";tests.mkdir(parents=True)
            for name in ("tools/run_tests.py","tools/native_test_evidence.py","tools/workspace.py","release/contract.toml"):
                path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text("original")
            source=tests/"test_owned.py"
            source.write_text("import unittest\nclass Original(unittest.TestCase):\n def test_owned(self): pass\n")
            subprocess.run(["git","init","-q",str(root)],check=True)
            subprocess.run(["git","add","."],cwd=root,check=True)
            name="original_execution_evidence_fixture"
            spec=importlib.util.spec_from_file_location(name,source)
            module=importlib.util.module_from_spec(spec);sys.modules[name]=module
            self.addCleanup(lambda:sys.modules.pop(name,None))
            spec.loader.exec_module(module)
            suite=unittest.defaultTestLoader.loadTestsFromModule(module)
            first=source_inputs(root,tests,suite)
            helper=root/"tools/workspace.py";helper.write_text("changed source association")
            second=source_inputs(root,tests,suite)
            self.assertNotEqual(first["tools/workspace.py"],second["tools/workspace.py"])
            source.rename(tests/"untracked.py")
            # Keep the same file available for introspection, now untracked.
            source.write_text("changed untracked implementation")
            subprocess.run(["git","rm","--cached","--force",str(source)],cwd=root,check=True,stdout=subprocess.DEVNULL)
            with self.assertRaisesRegex(ValueError,"tracked source"):
                source_inputs(root,tests,suite)

    def test_output_is_external_owner_only_and_never_overwrites_or_follows_links(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);software=root/"software";software.mkdir()
            target=root/"EXECUTION.json"
            self.assertEqual(digest(canonical({"passed":True})),write_new(target,{"passed":True},source_root=software))
            self.assertEqual(0o600,target.stat().st_mode & 0o777)
            with self.assertRaises(FileExistsError):write_new(target,{"passed":False},source_root=software)
            self.assertEqual({"passed":True},json.loads(target.read_bytes()))
            with self.assertRaises(ValueError):write_new(software/"record.json",{},source_root=software)
            linked=root/"linked";linked.symlink_to(software,target_is_directory=True)
            with self.assertRaises(ValueError):write_new(linked/"record.json",{},source_root=software)

    def test_observation_tool_has_no_optional_runtime_dependency(self):
        script="import sys,importlib.util;sys.path[:0]=["+repr(str(ROOT/"src"))+","+repr(str(ROOT/"tools"))+"];import native_test_evidence;assert importlib.util.find_spec('a_guavajam_native_contract_gfm_renderer') is None;assert importlib.util.find_spec('a_guavajam_static_website_generator') is None"
        subprocess.run([sys.executable,"-I","-S","-c",script],check=True,capture_output=True)
