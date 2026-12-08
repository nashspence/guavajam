"""The public locator is a native core input, including signer-free initialization."""
from contextlib import redirect_stdout
from dataclasses import replace
import importlib.util
import io
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from guavajam import bootstrap,publication_ref
from guavajam.contracts.publication import OBLIGATIONS


class NativePublicationTests(unittest.TestCase):
    def test_locator_parameter_drives_shared_ref_branch_and_local_initialization(self):
        declaration=OBLIGATIONS["publication.public-locator"]
        self.assertEqual("refs/heads/main",declaration.parameter("public_ref"))
        self.assertEqual(declaration.parameter("public_ref"),publication_ref.PUBLICATION_REF)
        changed=replace(declaration,parameters=(("public_ref","refs/heads/controlled-inspection"),))
        with patch.dict(OBLIGATIONS,{declaration.identifier:changed}):
            spec=importlib.util.spec_from_file_location("guavajam._qualified_publication_ref",publication_ref.__file__)
            observed=importlib.util.module_from_spec(spec);spec.loader.exec_module(observed)
            self.assertEqual("refs/heads/controlled-inspection",observed.PUBLICATION_REF)
            self.assertEqual("controlled-inspection",observed.PUBLICATION_BRANCH)
            with tempfile.TemporaryDirectory() as directory:
                root=Path(directory);settings=root/"work.env"
                settings.write_text("GUAVAJAM_REPO=example/native-contract\nGUAVAJAM_TOOL_REF="+"a"*40+
                                    "\nGUAVAJAM_TITLE=Native contract fixture\nGUAVAJAM_AUTHOR=Example Author\n")
                env={"GIT_CONFIG_GLOBAL":os.devnull,"GIT_CONFIG_SYSTEM":os.devnull,
                     "GIT_AUTHOR_NAME":"Example Author","GIT_AUTHOR_EMAIL":"author@example.test",
                     "GIT_COMMITTER_NAME":"Example Author","GIT_COMMITTER_EMAIL":"author@example.test"}
                with patch.dict(os.environ,env),patch.multiple(bootstrap,PUBLICATION_REF=observed.PUBLICATION_REF,
                        PUBLICATION_BRANCH=observed.PUBLICATION_BRANCH),redirect_stdout(io.StringIO()):
                    repo=bootstrap.bootstrap(settings,root/"publication",local=True)
                    self.assertEqual(observed.PUBLICATION_REF,subprocess.check_output(
                        ["git","symbolic-ref","HEAD"],cwd=repo,text=True).strip())
                self.assertTrue((repo/"content/manuscript.md").is_file())
                self.assertNotIn("content/manuscript.md",subprocess.check_output(
                    ["git","ls-files"],cwd=repo,text=True))
        self.assertEqual("refs/heads/main",publication_ref.PUBLICATION_REF)


if __name__=="__main__":unittest.main()
