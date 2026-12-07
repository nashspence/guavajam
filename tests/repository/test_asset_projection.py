"""Asset promises retain independent native facts and stable ordinary GFM locators."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from workspace import PROJECTS,CONTRACT_RENDERER_NAME
sys.path.insert(0,str(PROJECTS[CONTRACT_RENDERER_NAME]/'src'))
from guavajam.contracts.asset import OBLIGATIONS
from release_contract import behavior
from native_projection_fixture import assert_projection,assert_stable_change


class AssetProjectionTests(unittest.TestCase):
    def test_owned_asset_facts_are_in_core_native_input_and_exact_citable_gfm(self):
        facts=assert_projection(self,OBLIGATIONS,facts=46,documents=8)
        self.assertEqual({'kind':'integer','value':10*1024*1024},
                         facts['behavior','asset.bytes','parameter','maximum_bytes'])

    def test_a_changed_asset_bound_retains_locators_and_requires_exact_review(self):
        before=behavior.read_obligations(OBLIGATIONS)
        changed=dict(OBLIGATIONS);item=changed['asset.bytes']
        changed[item.identifier]=replace(item,parameters=(('maximum_bytes',8*1024*1024),))
        assert_stable_change(self,before,behavior.read_obligations(changed),
                             ('behavior','asset.bytes','parameter','maximum_bytes'))


if __name__=='__main__':unittest.main()
