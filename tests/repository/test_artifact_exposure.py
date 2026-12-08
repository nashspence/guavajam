"""Prepared bytes independently expose added commands, code, imports and opaque members."""
from pathlib import Path
import io
import json
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tools"))
from release_contract import artifact_exposure,exposure
from release_contract.scope import AccountingError


PROJECT="""[project]
name="example-library"
version="0.1.0"
description="Original inert library"
requires-python=">=3.12"
license="Apache-2.0"
dependencies=[]
[project.scripts]
example="example.command:main"
"""
HEADERS=b"""Metadata-Version: 2.4
Name: example-library
Version: 0.1.0
Summary: Original inert library
Requires-Python: >=3.12
License-Expression: Apache-2.0

"""


class ArtifactExposureTests(unittest.TestCase):
    def setUp(self):
        scratch=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.root=scratch/"source";self.root.mkdir()
        self.artifacts=scratch/"artifacts";self.artifacts.mkdir()
        subprocess.run(["git","init","-q","-b","main",str(self.root)],check=True,capture_output=True)
        self.write("library/pyproject.toml",PROJECT)
        self.code={"example/__init__.py":b'"""Original package."""\n',
                   "example/command.py":b'import os as platform\nread=platform.getenv\n'
                                        b'def main():\n    return read("EXAMPLE_SETTING")\n'}
        self.wheel=self.artifacts/"example_library-0.1.0-py3-none-any.whl"
        self.prefix="example_library-0.1.0.dist-info/"
        self.build()

    def write(self,name,text):
        path=self.root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text)

    def source(self):
        for name,raw in self.code.items():self.write("library/src/"+name,raw.decode())
        subprocess.run(["git","add","."],cwd=self.root,check=True,capture_output=True)
        return exposure.discover(self.root)

    def build(self,*,code=None,extra=None,scripts=None):
        values={**self.code} if code is None else dict(code)
        values.update({self.prefix+"METADATA":HEADERS,self.prefix+"WHEEL":b"Wheel-Version: 1.0\n",
                       self.prefix+"RECORD":b"",
                       self.prefix+"entry_points.txt":scripts or b"[console_scripts]\nexample=example.command:main\n"})
        values.update(extra or {})
        with zipfile.ZipFile(self.wheel,"w") as archive:
            for name,raw in values.items():archive.writestr(name,raw)
        return self.wheel

    def test_actual_runtime_bytes_and_candidates_agree_without_policy_or_execution(self):
        self.code["example/command.py"]+=b'raise AssertionError("Never execute this candidate")\n'
        self.build()
        source=self.source()
        prepared=artifact_exposure.discover(self.artifacts)
        self.assertEqual({"components":1,"runtime_inputs":2,"candidates":2},
                         artifact_exposure.reconcile_runtime(source,prepared))
        self.assertFalse((self.root/"release/contract.toml").exists())
        self.assertEqual(set(self.code),set(prepared["runtime_inputs"]["example-library"]))
        self.assertEqual(4,len(prepared["control_inputs"][self.wheel.name]))

    def test_injected_wheel_command_is_discovered_even_when_source_does_not_declare_it(self):
        source=self.source()
        self.build(scripts=b"[console_scripts]\nexample=example.command:main\nhidden=example.hidden:main\n")
        prepared=artifact_exposure.discover(self.artifacts)
        scripts={tuple(item["identity"]) for item in prepared["candidates"] if item["mechanism"]=="console-script"}
        self.assertIn(("hidden","example.hidden:main"),scripts)
        with self.assertRaisesRegex(AccountingError,"candidates differ"):
            artifact_exposure.reconcile_runtime(source,prepared)

    def test_added_removed_or_changed_runtime_members_cannot_be_hidden_by_source_owners(self):
        source=self.source()
        cases=[{**self.code,"example/hidden.py":b'import os\nos.getenv("UNDECLARED")\n'},
               {"example/__init__.py":self.code["example/__init__.py"]},
               {**self.code,"example/command.py":self.code["example/command.py"].replace(b"EXAMPLE_SETTING",b"OTHER_SETTING")}]
        for code in cases:
            with self.subTest(members=sorted(code)):
                self.build(code=code)
                with self.assertRaisesRegex(AccountingError,"membership or bytes"):
                    artifact_exposure.reconcile_runtime(source,artifact_exposure.discover(self.artifacts))

    def test_extra_native_artifact_cannot_be_omitted_by_component_policy(self):
        source=self.source()
        other=self.artifacts/"other-0.1.0-py3-none-any.whl"
        with zipfile.ZipFile(other,"w") as archive:
            archive.writestr("other.dist-info/METADATA",HEADERS.replace(b"example-library",b"other-library"))
            archive.writestr("other/__init__.py",b"")
        prepared=artifact_exposure.discover(self.artifacts)
        self.assertIn("other-library",prepared["runtime_inputs"])
        with self.assertRaises(AccountingError):artifact_exposure.reconcile_runtime(source,prepared)

    def test_cross_component_imports_and_unsupported_coordinates_are_stable_across_custody_paths(self):
        self.code["example/command.py"]=b'import os\nos.environ[key]\nfrom other import shared\n'
        self.write("consumer/pyproject.toml",PROJECT.replace("example-library","other-library")
                   .replace('example="example.command:main"','other="other:main"'))
        self.write("consumer/src/other/__init__.py","")
        with zipfile.ZipFile(self.artifacts/"other-0.1.0.whl","w") as archive:
            archive.writestr("other.dist-info/METADATA",HEADERS.replace(b"example-library",b"other-library"))
            archive.writestr("other.dist-info/entry_points.txt",b"[console_scripts]\nother=other:main\n")
            archive.writestr("other/__init__.py",b"")
        self.build()
        source=self.source()
        prepared=artifact_exposure.discover(self.artifacts)
        artifact_exposure.reconcile_runtime(source,prepared)
        self.assertEqual({"python-coupling","unsupported","console-script"},
                         {item["mechanism"] for item in prepared["candidates"]})
        self.assertNotEqual(source["candidates"][0]["observations"][0]["path"],
                            prepared["candidates"][0]["observations"][0]["path"])
        # A discovery agreement does not resolve the dynamic environment access.
        claims=[exposure.Disposition(item["component"],item["mechanism"],tuple(item["identity"]),
                                     "contractual","native.owner") for item in prepared["candidates"]]
        with self.assertRaises(AccountingError):
            exposure.reconcile(prepared,claims,authorities={(item.component,item.authority) for item in claims})

    def test_nonpython_and_unknown_wheel_metadata_remain_explicit(self):
        self.code["example/worker.js"]=b'globalThis.route="/new";\n'
        self.build(extra={self.prefix+"unrecognized.json":b"{}"})
        source=self.source()
        prepared=artifact_exposure.discover(self.artifacts)
        self.assertEqual({"example/worker.js",self.prefix+"unrecognized.json"},
                         {item["input"] for item in prepared["unhandled_sources"]})
        with self.assertRaises(AccountingError):artifact_exposure.reconcile_runtime(source,prepared)
        self.build()
        prepared=artifact_exposure.discover(self.artifacts)
        artifact_exposure.reconcile_runtime(source,prepared)
        self.assertEqual(1,len(prepared["unhandled_sources"]))

    def test_extension_members_and_source_distribution_roles_are_explicit(self):
        manifest={"manifest_version":3,"name":"example-extension","version":"0.1.0"}
        self.write("extension/src/manifest.json",json.dumps(manifest))
        self.write("extension/src/popup.js",'const action="capture";\n')
        with zipfile.ZipFile(self.artifacts/"extension.zip","w") as archive:
            archive.writestr("manifest.json",json.dumps(manifest))
            archive.writestr("popup.js",'const action="capture";\n')
            archive.writestr("REUSE.toml","version = 1\n")
            archive.writestr("LICENSES/Apache-2.0.txt","Original fixture legal text.\n")
        with tarfile.open(self.artifacts/"example_library-0.1.0.tar.gz","w:gz") as archive:
            for name,raw in {"PKG-INFO":HEADERS,"pyproject.toml":PROJECT.encode()}.items():
                item=tarfile.TarInfo("example_library-0.1.0/"+name);item.size=len(raw)
                archive.addfile(item,io.BytesIO(raw))
        prepared=artifact_exposure.discover(self.artifacts)
        artifact_exposure.reconcile_runtime(self.source(),prepared)
        self.assertEqual(["example_library-0.1.0.tar.gz"],prepared["source_distributions"])
        self.assertEqual(3,len(prepared["artifacts"]))
        self.assertEqual([{"artifact":"extension.zip","kind":"webextension"}],prepared["unhandled_roots"])
        self.assertEqual({"manifest.json","popup.js"},{item["input"] for item in prepared["unhandled_sources"]})
        self.assertEqual(2,len(prepared["control_inputs"]["extension.zip"]))

    def test_unknown_legal_shaped_executable_is_not_exempted_from_runtime_inventory(self):
        self.build(extra={"LICENSES/hidden.js":b"throw new Error('never execute');\n"})
        prepared=artifact_exposure.discover(self.artifacts)
        self.assertIn("LICENSES/hidden.js",prepared["runtime_inputs"]["example-library"])

    def test_duplicate_special_unsafe_overlapping_and_oversized_archive_members_fail_closed(self):
        cases=["duplicate","symlink","fifo","traversal","overlap","oversized","python-oversized"]
        for case in cases:
            with self.subTest(case=case):
                self.build()
                with zipfile.ZipFile(self.wheel,"a") as archive:
                    if case=="duplicate":
                        import warnings
                        with warnings.catch_warnings():
                            warnings.simplefilter("ignore",UserWarning)
                            archive.writestr("example/__init__.py",b"")
                    elif case in {"symlink","fifo"}:
                        info=zipfile.ZipInfo("example/special.py")
                        info.create_system=3;info.external_attr=(0o120777 if case=="symlink" else 0o010600)<<16
                        archive.writestr(info,b"target")
                    elif case=="traversal":archive.writestr("../escape.py",b"")
                    elif case=="overlap":
                        archive.writestr("example/file",b"")
                        archive.writestr("example/file/hidden.py",b"")
                    elif case=="oversized":
                        # Patch the declared central-directory size; no large fixture is needed.
                        archive.writestr("example/large.bin",b"x")
                    else:archive.writestr("example/large.py",b"#"+b"x"*exposure.MAX_SOURCE_BYTES)
                if case=="oversized":
                    raw=bytearray(self.wheel.read_bytes())
                    offset=0
                    while (offset:=raw.find(b"PK\x01\x02",offset))!=-1:
                        size=int.from_bytes(raw[offset+28:offset+30],"little")
                        if raw[offset+46:offset+46+size]==b"example/large.bin":
                            raw[offset+24:offset+28]=(artifact_exposure.MAX_MEMBER_BYTES+1).to_bytes(4,"little")
                            break
                        offset+=4
                    self.wheel.write_bytes(raw)
                with self.assertRaises(AccountingError):artifact_exposure.discover(self.artifacts)

    def test_artifacts_added_during_observation_cannot_escape_inventory_custody(self):
        original=artifact_exposure.package_owners
        def injected(inputs):
            with zipfile.ZipFile(self.artifacts/"late-0.1.0.whl","w") as archive:
                archive.writestr("late.dist-info/METADATA",HEADERS.replace(b"example-library",b"late-library"))
                archive.writestr("late/__init__.py",b"")
            return original(inputs)
        with patch.object(artifact_exposure,"package_owners",side_effect=injected):
            with self.assertRaisesRegex(AccountingError,"directory changed"):
                artifact_exposure.discover(self.artifacts)

    def test_namespace_or_single_module_ownership_cannot_be_shared_ambiguously(self):
        self.code={"example.py":b"import os\nos.getenv('VALUE')\n"}
        self.build()
        artifact_exposure.reconcile_runtime(self.source(),artifact_exposure.discover(self.artifacts))
        with zipfile.ZipFile(self.artifacts/"other-0.1.0.whl","w") as archive:
            archive.writestr("other.dist-info/METADATA",HEADERS.replace(b"example-library",b"other-library"))
            archive.writestr("example/hidden.py",b"")
        with self.assertRaisesRegex(AccountingError,"ambiguous import package"):
            artifact_exposure.discover(self.artifacts)


if __name__=="__main__":
    unittest.main()
