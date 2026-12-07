"""Resource/definition reading without coupling native fact identity to files."""
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from workspace import PROJECTS,CONTRACT_RENDERER_NAME
sys.path.insert(0,str(PROJECTS[CONTRACT_RENDERER_NAME]/'src'))
from guavajam.supporting_gfm import load_gfm_record
from release_contract.schema import read_resources,reader_facts
from release_contract.readable import verify_projection,ProjectionError
from a_guavajam_native_contract_gfm_renderer.render import write_output
from a_guavajam_native_contract_gfm_renderer.common import canonical,digest,document_path,context_anchor,RenderError

URI='urn:example:reading:v1'


def envelope(schema,resources=None):
    values={URI:json.dumps(schema)}|({} if resources is None else resources)
    return {'schema':'guavajam.contract-render-input.v1','component':'example','version':'0.1.0',
            'contract':read_resources(values,URI)}


class SchemaReadingTests(unittest.TestCase):
    def setUp(self):
        self.root=Path(self.enterContext(tempfile.TemporaryDirectory()))

    def output(self,value,name):
        output=self.root/name;ledger=write_output(value,output)
        verify_projection(value,output)
        return output,ledger

    def save(self,output,ledger):
        for name in ledger['files']:ledger['files'][name]=digest((output/name).read_bytes())
        (output/'RENDERING.json').write_bytes(canonical(ledger))

    def test_flat_property_growth_keeps_one_resource_document_with_complete_native_coverage(self):
        for count in (128,256,512):
            value=envelope({'type':'object','properties':{str(i):{'type':'string'} for i in range(count)}})
            output,ledger=self.output(value,str(count))
            self.assertEqual(2,len(ledger['files']))
            self.assertEqual(dict(reader_facts(value['contract'])).keys(),
                             {tuple(fact['coordinate']) for fact in ledger['facts']})
            self.assertEqual({document_path('example','json-schema',('profile',URI)),
                              document_path('example','json-schema',('resource',URI,'pointer',''))},set(ledger['files']))
            resource=output/document_path('example','json-schema',('resource',URI,'pointer',''))
            ast,_,_,_=load_gfm_record(resource,root=output)
            self.assertEqual(count+1,sum(block['t']=='Header' and block['c'][0]==2 for block in ast['blocks']))

    def test_actual_definitions_own_their_subtrees_while_literal_or_property_names_do_not(self):
        other='urn:example:other:v1'
        value=envelope({'$defs':{'a/b~c':{'properties':{'inline':True},'$defs':{'deep':{'type':'integer'}}}},
            'properties':{'$defs':{'type':'string'},'version':{'$ref':other+'#/properties/compatible'}},
            '$ref':'#/$defs/a~1b~0c','default':{'$defs':{'fake':True}}},
            {other:json.dumps({'properties':{'compatible':{'oneOf':[True,False]}}})})
        output,ledger=self.output(value,'definitions')
        expected={(URI,''),(other,''),(URI,'/$defs/a~1b~0c'),(URI,'/$defs/a~1b~0c/$defs/deep')}
        self.assertEqual({document_path('example','json-schema',('profile',URI))}|
                         {document_path('example','json-schema',('resource',uri,'pointer',location))
                          for uri,location in expected},set(ledger['files']))
        facts={tuple(fact['coordinate']):fact for fact in ledger['facts']}
        for uri,location,owner in ((URI,'/properties/$defs',''),
            (URI,'/$defs/a~1b~0c/properties/inline','/$defs/a~1b~0c'),
            (other,'/properties/compatible/oneOf/1','')):
            self.assertEqual(document_path('example','json-schema',('resource',uri,'pointer',owner)),
                             facts['json-schema',uri,location,'schema']['document'])
        self.assertFalse(any('/default/' in fact['coordinate'][2] for fact in ledger['facts']
                             if fact['coordinate'][1]!='profile'))
        for name in ledger['files']:
            ast,_,_,_=load_gfm_record(output/name,root=output)
            self.assertTrue(any(block['t']=='Header' and block['c'][0]==2 for block in ast['blocks']))

    def test_native_names_remain_literal_in_headings_and_navigation(self):
        names=('a~b~c','a$math$','[link]','<b>','*em*','`code`')
        value=envelope({'properties':{name:{'type':'string'} for name in names}})
        output,ledger=self.output(value,'literal-names')
        facts={tuple(fact['coordinate']) for fact in ledger['facts']}
        for name in names:
            pointer='/properties/'+name.replace('~','~0').replace('/','~1')
            self.assertIn(('json-schema',URI,pointer,'schema'),facts)

    def test_adding_an_earlier_property_or_definition_does_not_relocate_existing_facts(self):
        before=envelope({'properties':{'z':{'type':'string'}},'$defs':{'last':{'type':'integer'}}})
        after=envelope({'properties':{'a':True,'z':{'type':'string'}},
                        '$defs':{'first':False,'last':{'type':'integer'}}})
        _,left=self.output(before,'before');_,right=self.output(after,'after')
        left={tuple(f['coordinate']):f for f in left['facts']};right={tuple(f['coordinate']):f for f in right['facts']}
        self.assertLess(left.keys(),right.keys())
        for coordinate,fact in left.items():
            self.assertEqual((fact['document'],fact['anchor']),
                             (right[coordinate]['document'],right[coordinate]['anchor']))

    def test_rehashed_false_heading_navigation_scope_title_and_extra_context_are_rejected(self):
        value=envelope({'properties':{'alpha':{'type':'string'},'beta':False}})
        for fault in ('heading','navigation','missing-target','scope','title','extra'):
            output,ledger=self.output(value,fault)
            name=document_path('example','json-schema',('resource',URI,'pointer',''));path=output/name
            raw=path.read_text()
            contexts=re.findall(r'<a name="(context-[0-9a-f]{64})"></a>\n\n## ([^\n]+)',raw)
            self.assertEqual(3,len(contexts))
            if fault=='heading':raw=raw.replace('## Root schema\n','## An invented native root\n',1)
            elif fault=='navigation':
                target=context_anchor('example','json-schema',('profile',URI),'heading')
                raw=raw.replace('#'+target+')','#'+contexts[0][0]+')',1)
            elif fault=='missing-target':
                target,label=contexts[1];raw=raw.replace('<a name="'+target+'"></a>\n\n## '+label+'\n\n','',1)
            elif fault=='scope':
                first='<a name="'+contexts[0][0]+'"></a>\n\n## '+contexts[0][1]+'\n'
                second='<a name="'+contexts[1][0]+'"></a>\n\n## '+contexts[1][1]+'\n'
                raw=raw.replace(first,'SECTION-PLACEHOLDER',1).replace(second,first,1).replace('SECTION-PLACEHOLDER',second,1)
            elif fault=='title':raw=re.sub(r'(?m)^title:.*$','title: An unrelated resource',raw,count=1)
            else:raw+='\n<a name="context-'+('0'*64)+'"></a>\n\nUnowned schema prose.\n'
            self.assertNotEqual(raw,path.read_text(),fault);path.write_text(raw);self.save(output,ledger)
            with self.subTest(fault=fault),self.assertRaises(ProjectionError):verify_projection(value,output)

    def test_fresh_renderer_heading_fault_is_rejected_without_trusting_new_hashes(self):
        value=envelope({'properties':{'alpha':True}})
        with patch('a_guavajam_native_contract_gfm_renderer.schema._node_heading',return_value='An invented native claim'):
            output=self.root/'fresh-fault';write_output(value,output)
        with self.assertRaises(ProjectionError):verify_projection(value,output)

    def test_checker_reuses_one_validated_native_graph_without_rendering_expected_text(self):
        from release_contract import schema
        value=envelope({'properties':{'alpha':True}})
        output,_=self.output(value,'independent')
        with patch.object(schema,'Graph',wraps=schema.Graph) as graph, \
                patch('a_guavajam_native_contract_gfm_renderer.schema._node_heading',side_effect=AssertionError('renderer reused')), \
                patch('a_guavajam_native_contract_gfm_renderer.schema.keyword_text',side_effect=AssertionError('renderer reused')), \
                patch('a_guavajam_native_contract_gfm_renderer.schema.document',side_effect=AssertionError('renderer reused')), \
                patch('a_guavajam_native_contract_gfm_renderer.schema._navigation',side_effect=AssertionError('renderer reused')):
            verify_projection(value,output)
        self.assertEqual(1,graph.call_count)

    def test_complete_alternate_node_partition_keeps_exact_facts_and_addressability(self):
        value=envelope({'properties':{'alpha':{'type':'integer'},'beta':False}})
        output,ledger=self.output(value,'partition')
        selected=('resource',URI,'pointer','/properties/alpha')
        selected_facts=[fact for fact in ledger['facts'] if fact['coordinate'][1:3]==[URI,'/properties/alpha']]
        original=selected_facts[0]['document'];separate='content/supporting/spec-json-schema-'+('1'*64)+'.md'
        targets={fact['anchor'] for fact in selected_facts}|{
            context_anchor('example','json-schema',selected,role) for role in ('heading','navigation')}
        prefix,body=(output/original).read_text().split('<a name="metadata"></a>\n\n',1)
        anchors=re.findall(r'<a name="((?:contract|context)-[0-9a-f]{64})"></a>\n\n[^\n]+\n(?:\n|$)',body)
        pieces=re.findall(r'<a name="(?:contract|context)-[0-9a-f]{64}"></a>\n\n[^\n]+\n(?:\n|$)',body)
        self.assertEqual(len(anchors),len(pieces));self.assertEqual(len(targets),sum(a in targets for a in anchors))
        framing=prefix+'<a name="metadata"></a>\n\n'
        (output/original).write_text((framing+''.join(p for a,p in zip(anchors,pieces) if a not in targets)).rstrip()+'\n')
        (output/separate).write_text((framing+''.join(p for a,p in zip(anchors,pieces) if a in targets)).rstrip()+'\n')
        ledger['files'][separate]='0'*64
        for name in ledger['files']:
            path=output/name;raw=path.read_text()
            for target in targets:raw=raw.replace(Path(original).name+'#'+target,Path(separate).name+'#'+target)
            path.write_text(raw)
        for fact in selected_facts:fact['document']=separate
        # Incoming fact-link locations are presentation bytes, so bind their new bytes too.
        for fact in ledger['facts']:
            raw=(output/fact['document']).read_text();marker='<a name="'+fact['anchor']+'"></a>\n\n'
            paragraph=raw.split(marker,1)[1].split('\n',1)[0]+'\n'
            fact['passage_sha256']=digest(paragraph.encode())
        self.save(output,ledger)
        result=verify_projection(value,output)
        self.assertEqual(3,result['documents']);self.assertEqual(len(ledger['facts']),result['native_facts'])

    def test_document_byte_limit_fails_without_truncating_or_splitting_silently(self):
        value=envelope({'properties':{'alpha':True}});output=self.root/'oversize'
        with patch('a_guavajam_native_contract_gfm_renderer.common.MAX_RECORD_BYTES',128):
            with self.assertRaises(RenderError):write_output(value,output)
        self.assertFalse(output.exists())


if __name__=='__main__':unittest.main()
