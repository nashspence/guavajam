"""Publication promises project into exact native facts and stable citable passages."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tools"))
from workspace import PROJECTS,CONTRACT_RENDERER_NAME
sys.path.insert(0,str(PROJECTS[CONTRACT_RENDERER_NAME]/"src"))
from guavajam.contracts.publication import OBLIGATIONS
from release_contract import behavior
from native_projection_fixture import assert_projection,assert_stable_change


class PublicationProjectionTests(unittest.TestCase):
    def test_every_owned_publication_fact_is_in_the_installed_core_input_and_citable_gfm(self):
        facts=assert_projection(self,OBLIGATIONS,facts=62,documents=12)
        self.assertEqual({'kind': 'text', 'value': 'refs/heads/main'},
                         facts["behavior",'publication.public-locator',"parameter",'public_ref'])

    def test_changed_parameter_keeps_semantic_locations_and_requires_explicit_review(self):
        before=behavior.read_obligations(OBLIGATIONS)
        changed=dict(OBLIGATIONS);identity='publication.public-locator'
        item=changed[identity]
        changed[identity]=replace(item,parameters=tuple((name,'refs/heads/controlled-inspection' if name=='public_ref' else value)
                                                       for name,value in item.parameters))
        assert_stable_change(self,before,behavior.read_obligations(changed),
                             ("behavior",identity,"parameter",'public_ref'))


    def test_signature_policy_bound_change_preserves_locations_and_requires_review(self):
        before=behavior.read_obligations(OBLIGATIONS)
        changed=dict(OBLIGATIONS);item=changed['publication.signature-policy']
        changed[item.identifier]=replace(item,parameters=tuple(
            (key,32768 if key=='maximum_policy_bytes' else value) for key,value in item.parameters))
        assert_stable_change(self,before,behavior.read_obligations(changed),
                             ('behavior','publication.signature-policy','parameter','maximum_policy_bytes'))


    def test_citation_field_change_preserves_locations_and_requires_review(self):
        before=behavior.read_obligations(OBLIGATIONS)
        changed=dict(OBLIGATIONS);item=changed['publication.source-citation']
        changed[item.identifier]=replace(item,parameters=tuple(
            (key,('schema','revision','manuscript') if key=='identity_fields' else value) for key,value in item.parameters))
        assert_stable_change(self,before,behavior.read_obligations(changed),
                             ('behavior','publication.source-citation','parameter','identity_fields'))


    def test_archive_layout_change_preserves_locations_and_requires_review(self):
        before=behavior.read_obligations(OBLIGATIONS)
        changed=dict(OBLIGATIONS);item=changed['publication.archive-layout']
        changed[item.identifier]=replace(item,parameters=tuple(
            (key,32768 if key=='maximum_inventory_bytes' else value) for key,value in item.parameters))
        assert_stable_change(self,before,behavior.read_obligations(changed),
                             ('behavior','publication.archive-layout','parameter','maximum_inventory_bytes'))


if __name__=="__main__":unittest.main()
