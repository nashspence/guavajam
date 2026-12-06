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
        facts=assert_projection(self,OBLIGATIONS,facts=53,documents=12)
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


if __name__=="__main__":unittest.main()
