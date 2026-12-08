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
        facts=assert_projection(self,OBLIGATIONS,facts=140,documents=21)
        self.assertEqual({'kind':'integer','value':10*1024*1024},
                         facts['behavior','asset.bytes','parameter','maximum_bytes'])

    def test_a_changed_asset_bound_retains_locators_and_requires_exact_review(self):
        before=behavior.read_obligations(OBLIGATIONS)
        changed=dict(OBLIGATIONS);item=changed['asset.bytes']
        changed[item.identifier]=replace(item,parameters=(('maximum_bytes',8*1024*1024),))
        assert_stable_change(self,before,behavior.read_obligations(changed),
                             ('behavior','asset.bytes','parameter','maximum_bytes'))


    def test_changed_custody_record_bound_retains_all_other_fact_locators(self):
        before=behavior.read_obligations(OBLIGATIONS)
        changed=dict(OBLIGATIONS);item=changed['asset.pin-record']
        changed[item.identifier]=replace(item,parameters=tuple(
            (key,4096 if key=='maximum_record_bytes' else value) for key,value in item.parameters))
        assert_stable_change(self,before,behavior.read_obligations(changed),
                             ('behavior','asset.pin-record','parameter','maximum_record_bytes'))


    def test_changed_release_selection_rule_preserves_stable_fact_addresses(self):
        before=behavior.read_obligations(OBLIGATIONS)
        changed=dict(OBLIGATIONS);item=changed['asset.release-authorization']
        changed[item.identifier]=replace(item,parameters=tuple(
            (key,'local' if key=='remote_name_pattern' else value) for key,value in item.parameters))
        assert_stable_change(self,before,behavior.read_obligations(changed),
                             ('behavior','asset.release-authorization','parameter','remote_name_pattern'))


    def test_changed_operator_network_bound_preserves_all_other_fact_addresses(self):
        before=behavior.read_obligations(OBLIGATIONS)
        changed=dict(OBLIGATIONS);item=changed['asset.network-policy']
        changed[item.identifier]=replace(item,parameters=tuple(
            (key,8192 if key=='maximum_policy_bytes' else value) for key,value in item.parameters))
        assert_stable_change(self,before,behavior.read_obligations(changed),
                             ('behavior','asset.network-policy','parameter','maximum_policy_bytes'))


    def test_changed_collection_grace_preserves_all_other_native_fact_addresses(self):
        before=behavior.read_obligations(OBLIGATIONS)
        changed=dict(OBLIGATIONS);item=changed['asset.collection-plan']
        changed[item.identifier]=replace(item,parameters=tuple(
            (key,60 if key=='grace_days' else value) for key,value in item.parameters))
        assert_stable_change(self,before,behavior.read_obligations(changed),
                             ('behavior','asset.collection-plan','parameter','grace_days'))


    def test_changed_retirement_lookup_rule_preserves_all_other_native_fact_addresses(self):
        before=behavior.read_obligations(OBLIGATIONS)
        changed=dict(OBLIGATIONS);item=changed['asset.branch-retirement']
        changed[item.identifier]=replace(item,parameters=tuple(
            (key,'CONTROLLED_MISSING' if key=='missing_ref_pattern' else value) for key,value in item.parameters))
        assert_stable_change(self,before,behavior.read_obligations(changed),
                             ('behavior','asset.branch-retirement','parameter','missing_ref_pattern'))


if __name__=='__main__':unittest.main()
