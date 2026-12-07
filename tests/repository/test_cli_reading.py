"""Coherent command reading, separately owned context and stable primary names."""
import re
from pathlib import Path
import tempfile
import unittest
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests/repository')]
from workspace import PROJECTS,CONTRACT_RENDERER_NAME
sys.path.insert(0,str(PROJECTS[CONTRACT_RENDERER_NAME]/'src'))
from guavajam.contracts.argparse import ArgumentParser
from guavajam.contracts.cli import check_publications
from guavajam.supporting_gfm import load_gfm_record
from release_contract.cli import read_parser,reader_facts
from release_contract.readable import verify_projection,ProjectionError
from a_guavajam_native_contract_gfm_renderer.render import write_output
from a_guavajam_native_contract_gfm_renderer.common import canonical,digest,context_anchor
from test_readable_projection import native


class CliReadingTests(unittest.TestCase):
    def setUp(self):
        self.root=Path(self.enterContext(tempfile.TemporaryDirectory()))

    def output(self,value,name):
        output=self.root/name;ledger=write_output(value,output)
        verify_projection(value,output)
        return output,ledger

    def save(self,output,ledger):
        for name in ledger['files']:ledger['files'][name]=digest((output/name).read_bytes())
        (output/'RENDERING.json').write_bytes(canonical(ledger))

    def test_long_alias_addition_does_not_rename_parameter_group_facts_or_locations(self):
        before=None
        for index,aliases in enumerate(([],['--amount'],['--amount','-c'])):
            parser=ArgumentParser();group=parser.add_mutually_exclusive_group()
            group.add_argument('--count',*aliases,type=int);group.add_argument('--all',action='store_true')
            value=native(parser);output,ledger=self.output(value,str(index))
            facts={tuple(fact['coordinate']):fact for fact in ledger['facts']}
            self.assertEqual('--count',next(item['identity'] for item in value['contract']['parameters'] if item['destination']=='count'))
            self.assertEqual(['--all','--count'],value['contract']['groups'][0]['members'])
            if aliases:self.assertEqual(2,parser.parse_args(['--amount','2']).count)
            if before is not None:
                self.assertEqual(before.keys(),facts.keys())
                for coordinate,fact in facts.items():
                    self.assertEqual((before[coordinate]['document'],before[coordinate]['anchor']),
                                     (fact['document'],fact['anchor']))
                changed={coordinate for coordinate in facts if facts[coordinate]['native_sha256']!=before[coordinate]['native_sha256']}
                self.assertEqual({('guavajam','asset-pin','parameter','--count','names')},changed)
            before=facts

    def test_short_only_aliases_preserve_the_first_declared_spelling(self):
        for aliases in ([],['-a']):
            parser=ArgumentParser();parser.add_argument('-z',*aliases)
            record=read_parser(parser,['example'])
            self.assertEqual('-z',next(item['identity'] for item in record['parameters'] if item['destination']=='z'))

    def test_real_publication_check_is_one_headed_linked_command_with_complete_fact_coverage(self):
        value=native(check_publications());output,ledger=self.output(value,'publication')
        result=verify_projection(value,output)
        self.assertEqual(1,result['documents'])
        self.assertEqual(len(list(reader_facts(value['contract']))),result['native_facts'])
        self.assertGreater(len(value['contract']['parameters']),1)
        name=next(iter(ledger['files']));ast,anchors,_,_=load_gfm_record(output/name,root=output)
        headings=[block for block in ast['blocks'] if block['t']=='Header']
        expected=1+len(value['contract']['parameters'])+len(value['contract']['groups'])
        self.assertEqual([1]+[2]*expected,[block['c'][0] for block in headings])
        self.assertEqual(len(ledger['facts']),len({fact['anchor'] for fact in ledger['facts']}))
        self.assertTrue({fact['anchor'] for fact in ledger['facts']}<=anchors.keys())

    def test_rehashed_false_headings_navigation_and_extra_context_do_not_authorize_prose(self):
        value=native()
        for fault in ('heading','navigation','missing-target','extra','title','scope'):
            output,ledger=self.output(value,fault);name=next(iter(ledger['files']));path=output/name
            raw=path.read_text();contexts=re.findall(r'<a name="(context-[0-9a-f]{64})"></a>\n\n## ([^\n]+)',raw)
            self.assertGreater(len(contexts),1)
            target,label=next(item for item in contexts if item[1].startswith('Parameter '))
            if fault=='heading':raw=raw.replace('## '+label+'\n','## A misleading native claim\n',1)
            elif fault=='navigation':
                first=next(item[0] for item in contexts if item[0]!=target)
                raw=raw.replace('#'+target+')','#'+first+')',1)
            elif fault=='missing-target':raw=raw.replace('<a name="'+target+'"></a>\n\n## '+label+'\n\n','',1)
            elif fault=='extra':raw+='\n<a name="context-'+('0'*64)+'"></a>\n\nAn unowned promise.\n'
            elif fault=='scope':
                selected=[item for item in contexts if item[1].startswith('Parameter ')][:2]
                first='<a name="'+selected[0][0]+'"></a>\n\n## '+selected[0][1]+'\n'
                second='<a name="'+selected[1][0]+'"></a>\n\n## '+selected[1][1]+'\n'
                raw=raw.replace(first,'HEADING-PLACEHOLDER',1).replace(second,first,1).replace('HEADING-PLACEHOLDER',second,1)
            else:raw=re.sub(r'(?m)^title:.*$','title: A misleading command title',raw,count=1)
            self.assertNotEqual(raw,path.read_text(),fault);path.write_text(raw);self.save(output,ledger)
            with self.subTest(fault=fault),self.assertRaises(ProjectionError):verify_projection(value,output)

    def test_fact_accounting_accepts_a_separate_complete_parameter_section(self):
        value=native();output,ledger=self.output(value,'partition')
        original=next(iter(ledger['files']));path=output/original
        selected=next(tuple(fact['coordinate'][:-1]) for fact in ledger['facts'] if fact['coordinate'][-3]=='parameter')
        parameter_facts=[fact for fact in ledger['facts'] if tuple(fact['coordinate'][:-1])==selected]
        targets={fact['anchor'] for fact in parameter_facts}|{
            context_anchor(value['component'],'cli',selected,role) for role in ('heading','navigation')}
        prefix,body=path.read_text().split('<a name="metadata"></a>\n\n',1)
        blocks=re.findall(r'<a name="((?:contract|context)-[0-9a-f]{64})"></a>\n\n[^\n]+\n(?:\n|$)',body)
        pieces=re.findall(r'<a name="(?:contract|context)-[0-9a-f]{64}"></a>\n\n[^\n]+\n(?:\n|$)',body)
        self.assertEqual(len(blocks),len(pieces));self.assertEqual(len(targets),sum(anchor in targets for anchor in blocks))
        separate='content/supporting/spec-cli-'+('1'*64)+'.md'
        framing=prefix+'<a name="metadata"></a>\n\n'
        retained=framing+''.join(piece for anchor,piece in zip(blocks,pieces) if anchor not in targets)
        moved=framing+''.join(piece for anchor,piece in zip(blocks,pieces) if anchor in targets)
        heading=context_anchor(value['component'],'cli',selected,'heading')
        retained=retained.replace(Path(original).name+'#'+heading,Path(separate).name+'#'+heading)
        path.write_text(retained.rstrip()+'\n');(output/separate).write_text(moved.rstrip()+'\n')
        for fact in parameter_facts:fact['document']=separate
        ledger['files'][separate]='0'*64;self.save(output,ledger)
        result=verify_projection(value,output)
        self.assertEqual(2,result['documents']);self.assertEqual(len(ledger['facts']),result['native_facts'])


if __name__=='__main__':unittest.main()
