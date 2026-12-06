"""Small original artifact/native fixtures; these make no product-conformance claim."""
from pathlib import Path
import io
import json
import os
import shutil
import subprocess
import tarfile
import unittest
import zipfile

from guavajam.contracts.argparse import ArgumentParser
from guavajam.contracts.encoding import PROFILE,canonical,digest
from native_test_evidence import execute,write_bundle
from release_contract import cli,package,preparation
from release_contract.artifacts import discover_artifact_directory
from release_contract.evidence import artifact_inventory,tool_inputs,native_observation,behavior_observations
from release_contract.requirements import select
from release_contract.scope import check_source
from workspace import ROOT,CONTRACT_RENDERER_NAME,component_test_roots
from a_guavajam_native_contract_gfm_renderer.common import INPUT_SCHEMA
from a_guavajam_native_contract_gfm_renderer.render import write_output


class Fixture:
    def __init__(self,root,*,behavior=False,schema=False):
        self.root=Path(root)
        self.source=self.root/"software";self.source.mkdir()
        self.artifacts=self.root/"artifacts";self.artifacts.mkdir()
        self.bundle=self.root/"evidence"
        self.env={**os.environ,"GIT_CONFIG_GLOBAL":os.devnull,"GIT_CONFIG_SYSTEM":os.devnull}
        self.git("init","-q","-b","main")
        self.git("config","user.name","Original Binding Fixture")
        self.git("config","user.email","binding@example.org")
        policy='profile = "guavajam.release-scope.v1"\ntooling = []\n'
        self.projects={}
        for name,directory in (("guavajam","."),(CONTRACT_RENDERER_NAME,"renderer")):
            policy+='[[components]]\nname = '+json.dumps(name)+'\nroot = '+json.dumps(directory)+'\nkind = "python"\nallowed-dependencies = []\n'
            project=('[project]\nname = '+json.dumps(name)+'\nversion = "0.1.0"\n'
                'description = "Original binding fixture"\nrequires-python = ">=3.12,<3.13"\n'
                'license = "Apache-2.0"\ndependencies = []\n[project.scripts]\n')
            self.projects[name]=project
            self.write(Path(directory)/"pyproject.toml",project)
            self.write(Path(directory)/("tests/guavajam/test_original.py" if name=="guavajam" else "tests/test_original.py"),
                       "import unittest\nclass Original(unittest.TestCase):\n def test_first(self): pass\n def test_second(self): pass\n")
        self.write("release/contract.toml",policy)
        for name in ("tools/run_tests.py","tools/native_test_evidence.py","tools/workspace.py"):
            self.write(name,"# Original binding fixture input.\n")
        families={"fixture":{"component":"guavajam","qualification_scope":"fixture-observations",
                  "obligations":{"fixture.bound":["test_original.Original.test_first"]}}} if behavior else {}
        self.write("tools/release_contract/bindings.py",
                   "BINDINGS = "+repr({"profile":"guavajam.test-bindings.v1","families":families})+"\n")
        self.write("mise.toml",(ROOT/"mise.toml").read_text())
        self.write("uv.lock","# Original fixture lock input.\n")
        self.write("README.md","Original binding fixture.\n")
        self.git("add",".")
        self.git("-c","commit.gpgsign=false","commit","-qm","Original software fixture")
        self.revision=self.git("rev-parse","HEAD")
        self.build()
        scope=check_source(self.source)
        parser=ArgumentParser(description="Inspect an original fixture.")
        parser.add_argument("--mode",choices=["brief","complete"],default="brief")
        request={"schema":INPUT_SCHEMA,"component":"guavajam","version":"0.1.0",
                 "contract":cli.read_parser(parser,["guavajam","original"])}
        consumer={"schema":INPUT_SCHEMA,"component":CONTRACT_RENDERER_NAME,"version":"0.1.0",
                  "contract":cli.read_parser(ArgumentParser(description="An original renderer fixture."),["fixture-renderer"])}
        inputs=[request,consumer]
        if behavior:
            from guavajam.contracts.behavior import Obligation
            from release_contract.behavior import read_obligations
            promise=Obligation("fixture.bound","Original fixture bound.",("During this structural fixture.",),
                               "Retain the declared bound.",(("limit",10),))
            inputs.append({"schema":INPUT_SCHEMA,"component":"guavajam","version":"0.1.0",
                           "contract":read_obligations({promise.identifier:promise})})
        if schema:
            from release_contract.schema import read_resources
            uri='urn:fixture:source:v1'
            inputs.append({'schema':INPUT_SCHEMA,'component':'guavajam','version':'0.1.0',
                           'contract':read_resources({uri:'{"type":"array","maxItems":10}'},uri)})
        self.contract=package.prepare(inputs,scope=scope)
        self.projections={}
        for number,value in enumerate(package.render_inputs(self.contract,scope=scope)):
            output=self.root/("projection-"+str(number))
            write_output(value,output)
            self.projections[digest(canonical(value))]=output
        self.qualify_evidence()

    def qualify_evidence(self,bundle=None):
        if bundle is not None:
            self.bundle=Path(bundle)
        scope=check_source(self.source)
        selection=select(self.source)
        self.selection=selection
        inventory=artifact_inventory(discover_artifact_directory(self.artifacts)[0])
        roots=component_test_roots(self.source,scope)
        executions={}
        wheels={item["component"]:name for name,item in inventory.items() if item["format"]=="wheel"}
        for name,test_root in roots.items():
            ids=selection.requirements['components'][name]['tests']
            cases=[]
            for identity in ids:
                case=unittest.FunctionTestCase(lambda:None);case.id=lambda identity=identity:identity
                cases.append(case)
            record=execute(unittest.TestSuite(cases),package=name,version="0.1.0",
                           inputs=selection.sources[name],stream=io.StringIO())
            item={"installed":[wheels["guavajam"]]+([wheels[name]] if name!="guavajam" else []),
                  "sdist_content_parity":"passed","installed_smoke":"passed","test_execution":record}
            item['behavior_observations']=behavior_observations(record,component=name,version="0.1.0",
                families=selection.requirements['components'][name]['families'])
            executions[name]=item
        self.matrix={"schema":"guavajam.artifact-matrix-evidence.v1","encoding":PROFILE,
            "qualification_scope":"isolated-distributions","artifacts":inventory,
            "artifact_set_sha256":digest(canonical(inventory)),"tool_inputs":tool_inputs(self.source),
            "native_observations":native_observation(self.contract,inventory),
            "requirements":selection.requirements,"executions":executions}
        write_bundle(self.bundle,{"MATRIX.json":self.matrix,"CONTRACT.json":self.contract},source_root=self.source)

    def write(self,name,text):
        path=self.source/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text)

    def git(self,*args):
        return subprocess.check_output(["git",*args],cwd=self.source,env=self.env,stderr=subprocess.PIPE,text=True).strip()

    def build(self):
        for name,project in self.projects.items():
            stem=name.replace("-","_")+"-0.1.0"
            raw=("Metadata-Version: 2.4\nName: "+name+"\nVersion: 0.1.0\nSummary: Original binding fixture\n"
                 "Requires-Python: >=3.12,<3.13\nLicense-Expression: Apache-2.0\n\n").encode()
            with zipfile.ZipFile(self.artifacts/(stem+"-py3-none-any.whl"),"w") as archive:
                archive.writestr(stem+".dist-info/METADATA",raw)
            with tarfile.open(self.artifacts/(stem+".tar.gz"),"w:gz") as archive:
                for path,data in {"PKG-INFO":raw,"pyproject.toml":project.encode()}.items():
                    member=tarfile.TarInfo(stem+"/"+path);member.size=len(data)
                    archive.addfile(member,io.BytesIO(data))

    def prepare(self,**changes):
        options={"revision":self.revision,"artifacts":self.artifacts,"evidence":self.bundle,"projections":self.projections,"observed_contract":self.contract}
        options.update(changes)
        return preparation.prepare(self.source,**options)

    def copy_generated(self,target):
        for output in self.projections.values():
            ledger=json.loads((output/"RENDERING.json").read_bytes())
            for name in ledger["files"]:
                path=Path(target)/name;path.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(output/name,path)
