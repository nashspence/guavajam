"""Bounded analysis work without skipping public validation or semantic ownership."""
import copy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from workspace import PROJECTS,CONTRACT_RENDERER_NAME
sys.path.insert(0,str(PROJECTS[CONTRACT_RENDERER_NAME]/'src'))
from release_contract import behavior,package,schema
from test_contract_package import SCOPE,envelope,fixture_usage,original


def schemas(count):
    result=[]
    for number in range(count):
        root='urn:example:subject-'+str(number)+':v1'
        result.append(envelope(schema.read_resources({root:'{"type":"string"}'},root)))
    return result


class ContractAnalysisTests(unittest.TestCase):
    def test_subject_identity_work_scales_linearly_without_weakening_duplicate_ownership(self):
        counts=[]
        for size in (128,256):
            values=schemas(size)
            with patch.object(package,'_identity',wraps=package._identity) as identity:
                result=package.prepare(values,scope=SCOPE)
            counts.append(identity.call_count)
            self.assertEqual(size,len(result['components']['example']['native']))
            self.assertLessEqual(identity.call_count,4*size)
            with self.assertRaisesRegex(package.PackageError,'one native fact'):
                package.prepare([*values,copy.deepcopy(values[0])],scope=SCOPE)
        self.assertLessEqual(counts[1],2*counts[0]+2)

    def test_each_package_operation_builds_one_schema_graph_per_selected_input(self):
        values=original();before=package.prepare(values,scope=SCOPE)
        values[1]['contract']['resources'][values[1]['contract']['root']]='{"type":"array","maxItems":5}'
        after=package.prepare(values,scope=SCOPE)
        both=fixture_usage();both[0]['directions']=['accepted-input','emitted-output']
        operations=(
            (lambda:package.normative(before,scope=SCOPE),1),
            (lambda:package.digests(before,scope=SCOPE),1),
            (lambda:package.compare(before,before,scope=SCOPE,previous_usage=both,current_usage=both),2),
            (lambda:package.compare(before,after,scope=SCOPE,previous_usage=both,current_usage=both),2),
        )
        for operation,expected in operations:
            with self.subTest(operation=operations.index((operation,expected))):
                with patch.object(schema,'Graph',wraps=schema.Graph) as graph:operation()
                self.assertEqual(expected,graph.call_count)
        # Observation construction has its own public resource validation.
        inputs=original()
        with patch.object(schema,'Graph',wraps=schema.Graph) as graph:
            package.prepare(inputs,scope=SCOPE)
        self.assertEqual(1,graph.call_count)

    def test_standalone_schema_digests_and_comparisons_reuse_only_their_own_graphs(self):
        record=original()[1]['contract']
        for operation,expected in (
                (lambda:schema.normative(record),1),
                (lambda:schema.digests(record),1),
                (lambda:schema.compare(record,record,direction='accepted-input'),2)):
            with patch.object(schema,'Graph',wraps=schema.Graph) as graph:operation()
            self.assertEqual(expected,graph.call_count)

    def test_schema_public_entry_points_revalidate_changed_resources_on_every_invocation(self):
        for operation in (schema.normative,schema.digests,lambda value:list(schema.reader_facts(value)),
                schema.reader_subjects,schema.reader_links,schema.reader_contexts,
                lambda value:schema.compare(value,value,direction='accepted-input')):
            record=original()[1]['contract'];operation(record)
            record['resources'][record['root']]='{"properties":{"value":{"unsupported":true}}}'
            with self.assertRaises(ValueError):operation(record)

    def test_package_public_entry_points_do_not_reuse_proofs_after_external_mutation(self):
        for operation in (lambda value:package.validate(value,scope=SCOPE),
                lambda value:package.normative(value,scope=SCOPE),
                lambda value:package.digests(value,scope=SCOPE),
                lambda value:list(package.render_inputs(value,scope=SCOPE)),
                lambda value:package.compare(value,value,scope=SCOPE,previous_usage=fixture_usage(),current_usage=fixture_usage())):
            value=package.prepare(original(),scope=SCOPE);operation(value)
            selected=next(item for item in value['components']['example']['native'] if item['profile']==schema.PROFILE)
            selected['resources'][selected['root']]='{"unknown":true}'
            with self.assertRaises(package.PackageError):operation(value)

    def test_renderer_requests_and_returned_projections_are_detached_operation_snapshots(self):
        value=package.prepare(original(),scope=SCOPE);expected=copy.deepcopy(value)
        requests=package.render_inputs(value,scope=SCOPE);first=next(requests)
        value['components']['example']['native'][-1]['resources'].clear()
        self.assertEqual(expected,package.prepare([first,*requests],scope=SCOPE))
        projected=package.normative(expected,scope=SCOPE)
        projected['components']['example']['native'][0]['native']['obligations'].clear()
        self.assertTrue(expected['components']['example']['native'][0]['obligations'])

    def test_disjoint_behavior_fragments_still_obey_the_aggregate_finite_limit(self):
        items={
            'analysis.bound-'+str(number):{'subject':'Aggregate boundary','conditions':['When selected.'],
                'outcome':'Remain bounded.','parameters':{}}
            for number in range(10_001)
        }
        left=dict(list(items.items())[:5000]);right=dict(list(items.items())[5000:])
        values=[envelope({'profile':behavior.PROFILE,'obligations':part}) for part in (left,right)]
        with self.assertRaisesRegex(package.PackageError,'invalid native package input'):
            package.prepare(values,scope=SCOPE)


if __name__=='__main__':unittest.main()
