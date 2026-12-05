"""A native-reference fixture binds the selected commit, not an earlier applicable tree."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


class FreshSourceSelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scratch = tempfile.TemporaryDirectory(prefix="fresh-source-selection-")
        cls.addClassCleanup(scratch.cleanup)
        cls.root = Path(scratch.name)
        cls.source = cls.root / "software"; cls.source.mkdir()
        paths = subprocess.check_output(["git","ls-files","--cached","--others","--exclude-standard","-z"],cwd=ROOT)
        for raw in set(filter(None,paths.split(b"\0"))):
            path = Path(os.fsdecode(raw))
            if not (ROOT/path).is_file(): continue
            target=cls.source/path; target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(ROOT/path,target)
        cls.env = {**os.environ,"GIT_CONFIG_GLOBAL":os.devnull,"GIT_CONFIG_SYSTEM":os.devnull,
                   "GIT_TERMINAL_PROMPT":"0","PYTHONPATH":str(cls.source/"src")+os.pathsep+str(cls.source/"tools")}
        cls.run_command(["git","init","-q","-b","main"])
        cls.run_command(["git","config","user.name","Software Fixture"])
        cls.run_command(["git","config","user.email","fixture@example.org"])
        cls.run_command(["git","add","."])
        cls.run_command(["git","-c","commit.gpgsign=false","commit","-qm","Exact synthetic software"])
        cls.selected=cls.run_command(["git","rev-parse","HEAD"]).stdout.strip()
        cls.output=cls.root/"qualified"
        cls.run_command([sys.executable,"tests/repository/workflow_source_selection.py","--output",str(cls.output)])
        cls.receipt=json.loads((cls.output/"receipt.json").read_text())

    @classmethod
    def run_command(cls,args,check=True):
        result=subprocess.run(args,cwd=cls.source,env=cls.env,capture_output=True,text=True)
        if check and result.returncode:
            raise AssertionError("fresh fixture command failed\n"+result.stderr[-3000:])
        return result

    def test_fresh_fixture_binds_exact_clean_commit_and_every_actual_signed_document(self):
        result=self.receipt
        self.assertEqual(self.selected,result["software"]["revision"])
        self.assertEqual(result["software"]["revision"],result["origin"]["revision"])
        self.assertEqual(result["software"]["tree"],result["origin"]["tree"])
        self.assertEqual(set(result["generated_files"]),set(result["citations"]))
        self.assertTrue(result["generated_files"])
        for name,item in result["citations"].items():
            self.assertEqual(result["fixture_edition"],item["revision"])
            self.assertEqual((name,"metadata"),(item["document"],item["anchor"]))

    def test_new_software_commit_rejects_previous_native_reference_fixture_even_with_identical_tree(self):
        self.run_command(["git","-c","commit.gpgsign=false","commit","--allow-empty","-qm","A different candidate"])
        try:
            code = ('import sys;sys.path.insert(0,"tests/repository");'
                    'from workflow_source_selection import verify_exact_reference;'
                    'from workflow_session import software;'
                    'from pathlib import Path;'
                    'verify_exact_reference(Path(sys.argv[1]),software(Path.cwd()))')
            result=self.run_command([sys.executable,"-c",code,str(self.output/"generated")],check=False)
            self.assertNotEqual(0,result.returncode)
            self.assertIn("exact selected software revision",result.stderr)
        finally:
            self.run_command(["git","reset","--hard",self.selected])

    def test_dirty_software_and_existing_evidence_destination_are_rejected_without_overwrite(self):
        script=[sys.executable,"tests/repository/workflow_source_selection.py","--output",str(self.output)]
        self.assertNotEqual(0,self.run_command(script,check=False).returncode)
        before=(self.output/"receipt.json").read_bytes()
        path=self.source/"README.md"; saved=path.read_bytes(); path.write_bytes(saved+b"\nFixture change.\n")
        target=self.root/"dirty-evidence"
        try:
            result=self.run_command([*script[:-1],str(target)],check=False)
            self.assertNotEqual(0,result.returncode)
            self.assertFalse(target.exists())
            self.assertEqual(before,(self.output/"receipt.json").read_bytes())
        finally:
            path.write_bytes(saved)
