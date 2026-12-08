"""Real version changes preserve exact semantic deltas and independently reviewed uses."""
import copy
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from workspace import PROJECTS,CONTRACT_RENDERER_NAME
sys.path.insert(0,str(PROJECTS[CONTRACT_RENDERER_NAME]/'src'))
from guavajam.contracts.argparse import ArgumentParser
from release_contract import cli,schema,package,decisions,usage
from release_contract.scope import Component,Scope

SCOPE=Scope((Component('example','.','python',frozenset()),),())
FIRST,SECOND='urn:fixture:input:v1','urn:fixture:output:v1'


def contract(*,version='0.1.0',maximum=10,converter=int):
    parser=ArgumentParser(description='Inspect an original compatibility fixture.')
    parser.add_argument('--count',type=converter,default=1)
    inputs=[cli.read_parser(parser,['example'])]+[
        schema.read_resources({root:'{"type":"array","maxItems":'+str(maximum)+'}'},root)
        for root in (FIRST,SECOND)]
    return package.prepare([{'schema':'guavajam.contract-render-input.v1','component':'example',
                             'version':version,'contract':item} for item in inputs],scope=SCOPE)


def associations():
    return [{'component':'example','root':FIRST,'directions':['accepted-input']},
            {'component':'example','root':SECOND,'directions':['emitted-output']}]


def compare(before,after,*,old=None,new=None):
    return package.compare(before,after,scope=SCOPE,previous_usage=associations() if old is None else old,
                           current_usage=associations() if new is None else new)


def reviews(plan):
    return {key:{'before':plan['comparison']['before']['normative'],'after':plan['comparison']['after']['normative'],
                 'identities':item['identities'],'rationale':'An explicit original fixture decision.'}
            for key,item in plan['required'].items()}


class ContractApplicabilityTests(unittest.TestCase):
    def test_version_only_change_is_separate_from_unchanged_native_semantics(self):
        result=compare(contract(),contract(version='0.1.1'))
        self.assertEqual('review-required',result['status'])
        self.assertEqual('unchanged',result['semantic_status'])
        self.assertEqual([],result['changes'])
        self.assertEqual(1,len(result['applicability']))
        change=result['applicability'][0]
        self.assertEqual('component-version',change['kind'])
        self.assertEqual([{'coordinate':['example','version'],'before':'0.1.0','after':'0.1.1'}],change['comparison']['changes'])
        for name in ('native_payload','normative'):
            self.assertNotEqual(result['before'][name],result['after'][name])

    def test_narrowed_schemas_keep_their_coordinates_and_classification_across_a_version_bump(self):
        before=contract();same=compare(before,contract(maximum=5));bumped=compare(before,contract(version='0.1.1',maximum=5))
        self.assertEqual(same['changes'],bumped['changes'])
        self.assertEqual('breaking',bumped['semantic_status'])
        statuses={item['subject'][0]:item['comparison']['status'] for item in bumped['changes']}
        self.assertEqual({FIRST:'breaking',SECOND:'compatible'},statuses)
        for item in bumped['changes']:
            change=item['comparison']['changes'][0]
            self.assertEqual(['json-schema',item['subject'][0],'','maxItems'],change['coordinate'])
            self.assertEqual({'kind':'number','coefficient':'1','exponent':1},change['before'])
            self.assertEqual({'kind':'number','coefficient':'5','exponent':0},change['after'])

    def test_cli_conversion_change_is_not_hidden_by_component_version(self):
        same=compare(contract(),contract(converter=float))
        later=compare(contract(),contract(version='0.1.1',converter=float))
        self.assertEqual(same['changes'],later['changes'])
        changes=later['changes'][0]['comparison']['changes']
        self.assertIn(['example','parameter','--count','converter'],[change['coordinate'] for change in changes])

    def test_one_schema_used_both_ways_keeps_both_directional_results(self):
        both=associations();both[0]['directions']=['accepted-input','emitted-output']
        result=compare(contract(),contract(version='0.1.1',maximum=20),old=both,new=both)
        first=[item['comparison'] for item in result['changes'] if item['subject']==[FIRST]]
        self.assertEqual({'accepted-input':'compatible','emitted-output':'breaking'},
                         {item['direction']:item['status'] for item in first})

    def test_usage_change_requires_review_even_when_every_native_byte_is_identical(self):
        before=contract();later=associations();later[0]['directions']=['emitted-output']
        result=compare(before,before,new=later)
        self.assertEqual(result['before'],result['after'])
        self.assertEqual('unchanged',result['semantic_status'])
        self.assertEqual([],result['changes'])
        self.assertEqual(['schema-usage'],[item['kind'] for item in result['applicability']])
        self.assertEqual(associations(),result['schema_usage']['before'])
        self.assertEqual(later,result['schema_usage']['after'])

    def test_version_and_breaking_fact_have_separate_exact_review_requirements(self):
        before,after=contract(),contract(version='0.1.1',maximum=5)
        options={'scope':SCOPE,'previous_usage':associations(),'current_usage':associations()}
        plan=decisions.comparison(before,after,**options)
        required=list(plan['required'].values())
        self.assertEqual({'changes','applicability'},{item['category'] for item in required})
        self.assertEqual({'breaking','review-required'},{item['status'] for item in required})
        self.assertIn([['json-schema',FIRST,'','maxItems']],[item['identities'] for item in required])
        accepted=reviews(plan)
        decisions.review(before,after,decisions=accepted,**options)
        for key in accepted:
            changed=copy.deepcopy(accepted);del changed[key]
            with self.subTest(key=key),self.assertRaises(ValueError):decisions.review(before,after,decisions=changed,**options)
        with self.assertRaises(ValueError):decisions.review(before,contract(version='0.1.2',maximum=5),decisions=accepted,**options)

    def test_usage_review_cannot_be_replayed_with_a_different_old_or_new_association(self):
        native=contract();old=associations();new=associations();new[0]['directions']=['emitted-output']
        plan=decisions.comparison(native,native,scope=SCOPE,previous_usage=old,current_usage=new)
        accepted=reviews(plan)
        decisions.review(native,native,scope=SCOPE,previous_usage=old,current_usage=new,decisions=accepted)
        for previous,current in ((new,new),(old,old),(new,old)):
            with self.subTest(previous=previous,current=current),self.assertRaises(ValueError):
                decisions.review(native,native,scope=SCOPE,previous_usage=previous,current_usage=current,decisions=accepted)

    def test_schema_usage_never_infers_missing_membership_or_accepts_unowned_values(self):
        mutations=[lambda value:value.clear(),lambda value:value.pop(),lambda value:value.append(copy.deepcopy(value[0])),
                   lambda value:value[0].update(component='other'),lambda value:value[0].update(root='urn:fixture:unknown:v1'),
                   lambda value:value[0].update(directions=[]),lambda value:value[0].update(directions=['automatic']),
                   lambda value:value[0].update(directions=['accepted-input','accepted-input']),
                   lambda value:value[0].update(directions=['emitted-output','accepted-input']),
                   lambda value:value[0].update(unowned=True)]
        native=contract()
        for number,mutate in enumerate(mutations):
            value=associations();mutate(value)
            with self.subTest(number=number),self.assertRaises(ValueError):compare(native,native,new=value)

    def test_association_framing_rejects_wrong_types_without_reading_or_executing_sources(self):
        for value in (None,{},[True],[{'component':[], 'root':FIRST, 'directions':['accepted-input']}],
                      [{'component':'example','root':FIRST,'directions':[[]]}]):
            with self.subTest(value=value),self.assertRaises(ValueError):usage.validate(value)

    def test_returned_associations_are_detached_from_mutable_caller_selection(self):
        old,new=associations(),associations();result=compare(contract(),contract(),old=old,new=new)
        new[0]['directions'].append('emitted-output');old.clear()
        self.assertEqual(associations(),result['schema_usage']['before'])
        self.assertEqual(associations(),result['schema_usage']['after'])
