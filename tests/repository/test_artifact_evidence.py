"""Independent requirements reject missing observations and self-selected coverage."""
import copy
import io
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from guavajam.contracts.encoding import PROFILE,canonical,digest
from native_test_evidence import execute,write_bundle
from release_contract.evidence import behavior_observations,verify_matrix,read_bundle,native_observation
from release_contract.requirements import PROFILE as REQUIREMENTS,SELECTION
from workspace import CONTRACT_RENDERER_NAME


def observed(component,required,sources):
    cases=[]
    for identity in required['tests']:
        case=unittest.FunctionTestCase(lambda:None);case.id=lambda identity=identity:identity
        cases.append(case)
    record=execute(unittest.TestSuite(cases),package=component,version='0.1.0',inputs=sources,stream=io.StringIO())
    return {'installed':['guavajam.whl']+([component+'.whl'] if component!='guavajam' else []),
            'sdist_content_parity':'passed','installed_smoke':'passed','test_execution':record,
            'behavior_observations':behavior_observations(record,component=component,version='0.1.0',families=required['families'])}


def fixture():
    ids=['test_original.Original.test_first','test_original.Original.test_second']
    components={name:{'test_root':'tests/'+name,'tests':ids,'families':{}} for name in ('guavajam','consumer')}
    components['guavajam']['families']={'fixture':{'qualification_scope':'fixture-observations',
                                              'obligations':{'fixture.bound':[ids[0]]}}}
    requirements={'profile':REQUIREMENTS,'selection':SELECTION,'components':components}
    inventory={name+'.'+suffix:{'component':name,'version':'0.1.0','format':kind,'sha256':identity*64}
               for name in components for suffix,kind,identity in [('whl','wheel','a'),('tar.gz','sdist','b')]}
    sources={name:{'tests/original.py':'e'*64} for name in components}
    return {'schema':'guavajam.artifact-matrix-evidence.v1','encoding':PROFILE,
            'qualification_scope':'isolated-distributions','artifacts':inventory,
            'artifact_set_sha256':digest(canonical(inventory)),
            'tool_inputs':{'tools/check_artifacts.py':'f'*64},'native_observations':{},'requirements':requirements,
            'executions':{name:observed(name,value,sources[name]) for name,value in components.items()}}


class ArtifactEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.value=fixture()
        self.inventory=copy.deepcopy(self.value['artifacts'])
        self.sources={name:copy.deepcopy(item['test_execution']['source_inputs']) for name,item in self.value['executions'].items()}
        self.tools=copy.deepcopy(self.value['tool_inputs'])
        self.requirements=copy.deepcopy(self.value['requirements'])
        self.observations={}

    def verify(self,value):
        return verify_matrix(value,inventory=self.inventory,required_components=set(self.requirements['components']),
            expected_sources=self.sources,expected_tools=self.tools,expected_observations=self.observations,
            expected_requirements=self.requirements)

    def test_exact_executed_matrix_matches_independently_selected_requirements(self):
        self.assertIs(self.value,self.verify(self.value))

    def test_another_artifact_cannot_reuse_rehashed_inventory_evidence(self):
        self.value['artifacts']['consumer.whl']['sha256']='0'*64
        self.value['artifact_set_sha256']=digest(canonical(self.value['artifacts']))
        with self.assertRaises(ValueError):self.verify(self.value)

    def test_missing_extra_duplicate_or_different_installed_selection_is_rejected(self):
        for selected in ([],['consumer.whl'],['guavajam.whl','consumer.whl','other.whl'],['guavajam.whl','consumer.whl','consumer.whl']):
            changed=copy.deepcopy(self.value);changed['executions']['consumer']['installed']=selected
            with self.subTest(selected=selected),self.assertRaises(ValueError):self.verify(changed)

    def test_missing_or_unowned_required_component_execution_is_rejected(self):
        for name in ('omit','unowned'):
            changed=copy.deepcopy(self.value)
            if name=='omit':del changed['executions']['consumer']
            else:changed['executions']['unowned']=copy.deepcopy(changed['executions']['consumer'])
            with self.subTest(change=name),self.assertRaises(ValueError):self.verify(changed)

    def test_failed_not_executed_or_unsupported_tests_cannot_relabel_a_pass(self):
        for status in ('failed','not-executed','unsupported'):
            changed=copy.deepcopy(self.value)
            changed['executions']['consumer']['test_execution']['tests']['test_original.Original.test_first']=status
            with self.subTest(status=status),self.assertRaises(ValueError):self.verify(changed)

    def test_deleting_an_unbound_executed_test_and_decrementing_count_fails(self):
        changed=copy.deepcopy(self.value);execution=changed['executions']['consumer']['test_execution']
        del execution['tests']['test_original.Original.test_second'];execution['tests_run']-=1
        with self.assertRaises(ValueError):self.verify(changed)

    def test_removing_requirements_to_fit_changed_observations_is_not_independent_selection(self):
        changed=copy.deepcopy(self.value)
        selected=changed['requirements']['components']['consumer']['tests'];selected.pop()
        execution=changed['executions']['consumer']['test_execution']
        del execution['tests']['test_original.Original.test_second'];execution['tests_run']-=1
        with self.assertRaises(ValueError):self.verify(changed)

    def test_extra_or_substituted_passed_test_is_rejected(self):
        for fault in ('extra','substitute'):
            changed=copy.deepcopy(self.value);execution=changed['executions']['consumer']['test_execution']
            if fault=='substitute':del execution['tests']['test_original.Original.test_second']
            execution['tests']['test_unrelated.Original.test_pass']='passed';execution['tests_run']=len(execution['tests'])
            with self.subTest(fault=fault),self.assertRaises(ValueError):self.verify(changed)

    def test_changed_test_or_verifier_sources_cannot_reuse_old_observations(self):
        for field in ('test','tool'):
            changed=copy.deepcopy(self.value)
            if field=='test':changed['executions']['consumer']['test_execution']['source_inputs']['tests/original.py']='0'*64
            else:changed['tool_inputs']['tools/check_artifacts.py']='0'*64
            with self.subTest(field=field),self.assertRaises(ValueError):self.verify(changed)

    def test_family_observations_must_match_exact_release_specific_associations(self):
        for fault in ('omit','unowned','stale','scope'):
            changed=copy.deepcopy(self.value);families=changed['executions']['guavajam']['behavior_observations']
            if fault=='omit':families.clear()
            elif fault=='unowned':families['extra']=copy.deepcopy(families['fixture'])
            elif fault=='stale':families['fixture']['obligations']['fixture.bound']['tests']=['test_original.Original.test_second']
            else:families['fixture']['qualification_scope']='unrelated-observations'
            with self.subTest(fault=fault),self.assertRaises(ValueError):self.verify(changed)

    def renderer(self):
        name=CONTRACT_RENDERER_NAME
        selected={'test_root':'renderer/tests','tests':['test_original.Original.test_first'],'families':{}}
        self.requirements['components'][name]=selected
        self.value['requirements']=copy.deepcopy(self.requirements)
        self.sources[name]={'tests/original.py':'e'*64}
        item={'component':name,'version':'0.1.0','format':'wheel','sha256':'c'*64}
        self.inventory[name+'.whl']=item
        self.value['artifacts']=copy.deepcopy(self.inventory)
        self.value['artifact_set_sha256']=digest(canonical(self.inventory))
        self.value['executions'][name]=observed(name,selected,self.sources[name])
        self.native={'components':{owner:{'version':'0.1.0','native':[{'bound':10}]} for owner in ('guavajam',name)}}
        self.observations=native_observation(self.native,self.inventory)
        self.value['native_observations']=copy.deepcopy(self.observations)

    def test_native_observation_requires_exact_executed_observer_environment(self):
        self.renderer();self.verify(self.value)
        for key,value in [('sha256','3'*64),('observer','consumer'),('installed',['consumer.whl'])]:
            changed=copy.deepcopy(self.value);changed['native_observations']['components']['guavajam'][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):self.verify(changed)

    def test_native_observation_cannot_claim_an_unexecuted_observer(self):
        self.value['native_observations']={'sha256':'2'*64,'components':{'guavajam':{
            'sha256':'2'*64,'observer':CONTRACT_RENDERER_NAME,'installed':['guavajam.whl']}}}
        self.observations=copy.deepcopy(self.value['native_observations'])
        with self.assertRaises(ValueError):self.verify(self.value)

    def test_retained_bundle_keeps_one_exact_native_payload_and_rejects_replacement(self):
        self.renderer()
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);software=root/'software';software.mkdir();bundle=root/'evidence'
            write_bundle(bundle,{'MATRIX.json':self.value,'CONTRACT.json':self.native},source_root=software)
            self.assertEqual(0o700,bundle.stat().st_mode & 0o777)
            self.assertEqual(0o600,(bundle/'CONTRACT.json').stat().st_mode & 0o777)
            matrix,native=read_bundle(bundle)
            self.assertEqual(self.value,matrix);self.assertEqual(self.native,native)
            changed=copy.deepcopy(self.native);changed['components']['guavajam']['native']=[{'bound':20}]
            (bundle/'CONTRACT.json').write_bytes(canonical(changed))
            with self.assertRaises(ValueError):read_bundle(bundle)

    def test_missing_extra_or_symlinked_retained_payloads_are_not_custody(self):
        self.renderer()
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);software=root/'software';software.mkdir()
            for fault in ('missing','extra','symlink'):
                bundle=root/fault
                write_bundle(bundle,{'MATRIX.json':self.value,'CONTRACT.json':self.native},source_root=software)
                if fault=='missing':(bundle/'CONTRACT.json').unlink()
                elif fault=='extra':(bundle/'EXTRA.json').write_text('{}')
                else:
                    actual=root/'actual-contract'
                    (bundle/'CONTRACT.json').rename(actual)
                    (bundle/'CONTRACT.json').symlink_to(actual)
                with self.subTest(fault=fault),self.assertRaises(ValueError):read_bundle(bundle)

    def test_failed_bundle_write_never_publishes_partial_or_overwrites_existing_custody(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);software=root/'software';software.mkdir();bundle=root/'evidence'
            with self.assertRaises(ValueError):
                write_bundle(bundle,{'FIRST.json':{'passed':True},'INVALID.json':{'unsupported':object()}},source_root=software)
            self.assertFalse(bundle.exists())
            self.assertFalse(bundle.with_name(bundle.name+'.writing').exists())
            write_bundle(bundle,{'MATRIX.json':self.value},source_root=software)
            before=(bundle/'MATRIX.json').read_bytes()
            with self.assertRaises(ValueError):write_bundle(bundle,{'MATRIX.json':{}},source_root=software)
            self.assertEqual(before,(bundle/'MATRIX.json').read_bytes())
            self.assertEqual((self.value,None),read_bundle(bundle))

    def test_isolated_matrix_grants_no_release_authorization_or_unexecuted_pass(self):
        for mutate in (
            lambda value:value.update(qualification_scope='complete-release'),
            lambda value:value.update(release_authorized=True),
            lambda value:value['executions']['consumer'].update(installed_smoke='not-executed'),
            lambda value:value['executions']['consumer']['test_execution'].update(version='0.1.1')):
            changed=copy.deepcopy(self.value);mutate(changed)
            with self.assertRaises(ValueError):self.verify(changed)
