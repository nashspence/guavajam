"""Media facts use the existing independently checked projection and review boundary."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from workspace import PROJECTS,CONTRACT_RENDERER_NAME
sys.path.insert(0,str(PROJECTS[CONTRACT_RENDERER_NAME]/'src'))
from guavajam.contracts.media import OBLIGATIONS
from release_contract import behavior
from native_projection_fixture import assert_projection,assert_stable_change


class MediaProjectionTests(unittest.TestCase):
    def test_owned_media_promises_join_native_core_and_exact_citable_gfm(self):
        facts=assert_projection(self,OBLIGATIONS,facts=72,documents=11)
        self.assertEqual({'kind':'integer','value':20*1024**3},
                         facts['behavior','media.budgets','parameter','maximum_media_bytes'])

    def test_changed_media_probe_bound_keeps_fact_locators_and_requires_review(self):
        before=behavior.read_obligations(OBLIGATIONS)
        changed=dict(OBLIGATIONS);item=changed['media.probe']
        changed[item.identifier]=replace(item,parameters=tuple(
            (key,32*1024*1024 if key=='maximum_probe_bytes' else value) for key,value in item.parameters))
        assert_stable_change(self,before,behavior.read_obligations(changed),
                             ('behavior','media.probe','parameter','maximum_probe_bytes'))


if __name__=='__main__':unittest.main()
