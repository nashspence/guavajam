"""Source promises project into exact native facts and stable citable passages."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tools"))
from workspace import PROJECTS,CONTRACT_RENDERER_NAME
sys.path.insert(0,str(PROJECTS[CONTRACT_RENDERER_NAME]/"src"))
from guavajam.contracts.source import OBLIGATIONS
from release_contract import behavior
from native_projection_fixture import assert_projection,assert_stable_change


class SourceProjectionTests(unittest.TestCase):
    def test_every_owned_source_fact_is_in_the_installed_core_input_and_citable_gfm(self):
        facts=assert_projection(self,OBLIGATIONS,facts=180,documents=33)
        self.assertEqual({'kind': 'integer', 'value': 5},
                         facts["behavior",'supporting.outline',"parameter",'maximum_level'])

    def test_changed_parameter_keeps_semantic_locations_and_requires_explicit_review(self):
        before=behavior.read_obligations(OBLIGATIONS)
        changed=dict(OBLIGATIONS);identity='supporting.outline'
        item=changed[identity]
        changed[identity]=replace(item,parameters=tuple((name,4 if name=='maximum_level' else value)
                                                       for name,value in item.parameters))
        assert_stable_change(self,before,behavior.read_obligations(changed),
                             ("behavior",identity,"parameter",'maximum_level'))


    def test_snapshot_budget_change_preserves_existing_fact_locations_and_requires_review(self):
        before=behavior.read_obligations(OBLIGATIONS)
        changed=dict(OBLIGATIONS);item=changed['source.snapshot-budgets']
        changed[item.identifier]=replace(item,parameters=tuple(
            (key,10*1024*1024 if key=='maximum_blob_bytes' else value) for key,value in item.parameters))
        assert_stable_change(self,before,behavior.read_obligations(changed),
                             ('behavior','source.snapshot-budgets','parameter','maximum_blob_bytes'))

    def test_authorship_budget_change_preserves_fact_locations_and_requires_review(self):
        before=behavior.read_obligations(OBLIGATIONS)
        changed=dict(OBLIGATIONS);item=changed['source.work-authors']
        changed[item.identifier]=replace(item,parameters=tuple(
            (key,31 if key=='maximum_authors' else value) for key,value in item.parameters))
        assert_stable_change(self,before,behavior.read_obligations(changed),
                             ('behavior','source.work-authors','parameter','maximum_authors'))

    def test_manuscript_anchor_grammar_change_preserves_locations_and_requires_review(self):
        before=behavior.read_obligations(OBLIGATIONS)
        changed=dict(OBLIGATIONS);item=changed['source.manuscript-outline']
        changed[item.identifier]=replace(item,parameters=tuple(
            (key,1 if key=='maximum_blank_lines_after_anchor' else value) for key,value in item.parameters))
        assert_stable_change(self,before,behavior.read_obligations(changed),
                             ('behavior','source.manuscript-outline','parameter','maximum_blank_lines_after_anchor'))


    def test_private_archive_depth_change_preserves_locations_and_requires_review(self):
        before=behavior.read_obligations(OBLIGATIONS)
        changed=dict(OBLIGATIONS);item=changed['source.private-archives']
        changed[item.identifier]=replace(item,parameters=tuple(
            (key,2 if key=='maximum_depth' else value) for key,value in item.parameters))
        assert_stable_change(self,before,behavior.read_obligations(changed),
                             ('behavior','source.private-archives','parameter','maximum_depth'))


if __name__=="__main__":unittest.main()
