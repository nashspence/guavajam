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
from native_test_evidence import execute,source_inputs,write_bundle
from release_contract import cli,package,preparation
from release_contract.artifacts import discover_artifact_directory
from release_contract.evidence import artifact_inventory,CATALOG_BINDINGS,catalog_observations,tool_inputs,native_observation,S3_BINDINGS,s3_configuration_observations,PUBLICATION_BINDINGS,publication_observations,SOURCE_BINDINGS,source_observations
from release_contract.scope import check_source
from workspace import ROOT,CONTRACT_RENDERER_NAME,component_test_roots
from a_guavajam_native_contract_gfm_renderer.common import INPUT_SCHEMA
from a_guavajam_native_contract_gfm_renderer.render import write_output


class Fixture:
    def __init__(self,root):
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
            self.write(Path(directory)/("tests/guavajam/original.py" if name=="guavajam" else "tests/original.py"),
                       "# Original structural fixture input, never executed as product evidence.\n")
        self.write("release/contract.toml",policy)
        for name in ("tools/run_tests.py","tools/native_test_evidence.py","tools/workspace.py"):
            self.write(name,"# Original binding fixture input.\n")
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
        self.contract=package.prepare([request,consumer],scope=scope)
        self.projections={}
        for number,value in enumerate(package.render_inputs(self.contract,scope=scope)):
            output=self.root/("projection-"+str(number))
            write_output(value,output)
            self.projections[digest(canonical(value))]=output
        inventory=artifact_inventory(discover_artifact_directory(self.artifacts)[0])
        roots=component_test_roots(self.source,scope)
        executions={}
        wheels={item["component"]:name for name,item in inventory.items() if item["format"]=="wheel"}
        for name,test_root in roots.items():
            ids=sorted({test for names in (CATALOG_BINDINGS|S3_BINDINGS|PUBLICATION_BINDINGS|SOURCE_BINDINGS).values() for test in names}) if name=="guavajam" else ["original.fixture.test_observation"]
            cases=[]
            for identity in ids:
                case=unittest.FunctionTestCase(lambda:None);case.id=lambda identity=identity:identity
                cases.append(case)
            record=execute(unittest.TestSuite(cases),package=name,version="0.1.0",
                           inputs=source_inputs(self.source,test_root,[]),stream=io.StringIO())
            item={"installed":[wheels["guavajam"]]+([wheels[name]] if name!="guavajam" else []),
                  "sdist_content_parity":"passed","installed_smoke":"passed","test_execution":record}
            if name=="guavajam":
                item["catalog_observations"]=catalog_observations(record,version="0.1.0")
                item["s3_configuration_observations"]=s3_configuration_observations(record,version="0.1.0")
                item["publication_observations"]=publication_observations(record,version="0.1.0")
                item["source_observations"]=source_observations(record,version="0.1.0")
            executions[name]=item
        self.matrix={"schema":"guavajam.artifact-matrix-evidence.v1","encoding":PROFILE,
            "qualification_scope":"isolated-distributions","artifacts":inventory,
            "artifact_set_sha256":digest(canonical(inventory)),"tool_inputs":tool_inputs(self.source),
            "native_observations":native_observation(self.contract,inventory),
            "executions":executions}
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
