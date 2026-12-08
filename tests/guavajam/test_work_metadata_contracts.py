"""Native manuscript metadata promises constrain real source and identifier readers."""
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from guavajam import bibliography,identifiers,subject_metadata,validate_sources
from guavajam.asset_policy import AssetError
from guavajam.contracts.source import OBLIGATIONS
from test_source_contracts import altered,isolated
from test_subject_metadata import frontmatter
from test_validate_sources import METADATA,MANUSCRIPT

MANUSCRIPT_PATH=Path('content/manuscript.md')


@contextmanager
def fresh_metadata_readers():
    """Import consumers against the controlled native declarations, without stale constants."""
    identifier_reader=isolated(identifiers)
    with patch.dict(sys.modules,{'guavajam.identifiers':identifier_reader}):
        bibliography_reader=isolated(bibliography)
        with patch.dict(sys.modules,{'guavajam.bibliography':bibliography_reader}):
            yield isolated(validate_sources),bibliography_reader,identifier_reader


class WorkMetadataContractTests(unittest.TestCase):
    def test_parser_profile_suffixes_and_exact_tool_pin_are_consumed(self):
        self.assertTrue(any(node['t']=='Math' for node in validate_sources.walk(
            validate_sources.parse_pandoc('Math $x$.\n')['blocks'])))
        changed=altered('source.work-profile',pandoc_reader='gfm-tex_math_dollars')
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            reader=isolated(validate_sources)
            self.assertFalse(any(node['t']=='Math' for node in reader.walk(reader.parse_pandoc('Math $x$.\n')['blocks'])))
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'content').mkdir()
            (root/MANUSCRIPT_PATH).write_text(frontmatter(METADATA)+MANUSCRIPT)
            extra=Path('content/passive.markdown');(root/extra).write_bytes(b'\xff\n')
            self.assertTrue(validate_sources.validate_repository(root,[MANUSCRIPT_PATH,extra]))
            changed=altered('source.work-profile',markdown_suffixes=('.md',))
            with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
                reader=isolated(validate_sources)
                self.assertEqual([],reader.validate_repository(root,[MANUSCRIPT_PATH,extra]))
            changed=altered('source.work-profile',pandoc_version='0.0.0')
            with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
                self.assertIn('expected 0.0.0',str(validate_sources.validate_repository(root,[MANUSCRIPT_PATH],enforce_version=True)))

    def test_frontmatter_line_bound_and_literal_yaml_rules_are_enforced(self):
        source=frontmatter(METADATA)+MANUSCRIPT
        close=source.splitlines().index('---',1)
        self.assertEqual([],validate_sources.validate_front_matter(MANUSCRIPT_PATH,source)[3])
        for maximum,valid in ((close,True),(close-1,False)):
            changed=altered('source.work-frontmatter',maximum_lines=maximum)
            with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
                errors=validate_sources.validate_front_matter(MANUSCRIPT_PATH,source)[3]
                self.assertEqual(valid,not errors)
        for header in ('title: First\ntitle: Second\n','title: yes\n','title: &name Evidence\nauthor: *name\n',
                       'authors: [{name: Writer}]\n','title: |\n  Evidence\n'):
            text='---\n'+header+'---\n\nOrdinary prose.\n'
            with self.subTest(header=header):
                self.assertTrue(validate_sources.validate_front_matter(MANUSCRIPT_PATH,text)[3])

    def test_required_optional_and_schema_fields_are_consumed(self):
        self.assertEqual([],validate_sources.validate_work_fields(MANUSCRIPT_PATH,METADATA))
        original=OBLIGATIONS['source.work-metadata']
        cases=({'required_fields':original.parameter('required_fields')+('review',)},
               {'optional_fields':tuple(key for key in original.parameter('optional_fields') if key!='abstract')},
               {'schema':'guavajam.controlled.v1'})
        for parameters in cases:
            changed=altered('source.work-metadata',**parameters)
            with patch.dict(OBLIGATIONS,{changed.identifier:changed}),fresh_metadata_readers() as (reader,_,__):
                facts={**METADATA,'abstract':'A literal summary.'} if 'optional_fields' in parameters else METADATA
                self.assertTrue(reader.validate_work_fields(MANUSCRIPT_PATH,facts))

    def test_rights_language_and_schema_type_are_consumed(self):
        cases=({'rights':('CC0-1.0',)}, {'language_pattern':r'fr\Z'}, {'schema_types':('CreativeWork',)})
        for parameters in cases:
            changed=altered('source.work-metadata',**parameters)
            with patch.dict(OBLIGATIONS,{changed.identifier:changed}),fresh_metadata_readers() as (reader,_,__):
                bad={**METADATA,'schema_type':'ScholarlyArticle'}
                good={**METADATA,'rights':'CC0-1.0','language':'fr','schema_type':'CreativeWork'}
                self.assertTrue(reader.validate_work_fields(MANUSCRIPT_PATH,bad))
                self.assertEqual([],reader.validate_work_fields(MANUSCRIPT_PATH,good))

    def test_authorship_count_ordered_name_bytes_and_fields_are_consumed(self):
        changed=altered('source.work-authors',maximum_authors=1,maximum_ordered_name_bytes=4,ordered_fields=('name',))
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            reader=isolated(bibliography)
            self.assertEqual([{'name':'éé'}],reader.ordered_authors({'authors':[{'name':'éé'}]}))
            for authors in ([{'name':'a'},{'name':'b'}],[{'name':'ééé'}],
                            [{'name':'a','orcid':'0000-0002-1825-0097'}]):
                with self.subTest(authors=authors),self.assertRaises(AssetError):reader.ordered_authors({'authors':authors})
            # The byte ceiling belongs to ordered names, not the older single-name form.
            self.assertEqual([{'name':'ééé'}],reader.ordered_authors({'author':'ééé'}))
        ordered=[{'name':'Second *literal*'},{'name':'First <literal>'}]
        self.assertEqual(ordered,bibliography.ordered_authors({'authors':ordered}))

    def test_identifier_namespaces_and_each_grammar_are_consumed(self):
        changed=altered('source.work-identifiers',work_namespaces=('concept_doi',))
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            reader=isolated(identifiers)
            self.assertTrue(reader.check_identifier_map({'wikidata':'Q1'},reader.WORK_IDS,'work'))
            self.assertEqual([],reader.check_identifier_map({'concept_doi':'10.1234/example'},reader.WORK_IDS,'work'))
        cases=(('doi_pattern','concept_doi','10.1234/example'),('arxiv_new_pattern','arxiv','2601.00001'),
            ('arxiv_old_pattern','arxiv','math/0301234'),('openalex_pattern','openalex','W1'),
            ('wikidata_pattern','wikidata','Q1'),('orcid_pattern','orcid','0000-0002-1825-0097'))
        for parameter,kind,value in cases:
            self.assertIsNone(identifiers.identifier_error(kind,value))
            changed=altered('source.work-identifiers',**{parameter:r'(?!)'})
            with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
                self.assertIsNotNone(isolated(identifiers).identifier_error(kind,value))

    def test_arxiv_dates_and_orcid_check_digits_remain_offline(self):
        for value in ('0704.0001','1412.0001','1501.00001','2601.00001','math/0301234'):
            with self.subTest(value=value):self.assertTrue(identifiers.valid_arxiv(value))
        for value in ('0703.0001','0704.00001','1412.00001','1501.0001','2600.00001','2601.00001v2'):
            with self.subTest(value=value):self.assertFalse(identifiers.valid_arxiv(value))
        # Original synthetic check digits prove syntax, without asserting registry membership.
        for value in ('0000-0000-0000-0001','0000-0000-0000-001X'):
            self.assertTrue(identifiers.valid_orcid(value))
            self.assertFalse(identifiers.valid_orcid(value[:-1]+'0'))

    def test_subject_cardinality_and_utf8_byte_budgets_are_consumed(self):
        changed=altered('source.work-subjects',maximum_terms=1,maximum_term_bytes=4,maximum_uri_bytes=8)
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            reader=isolated(subject_metadata)
            for facts in ({'keywords':['éé']},{'subjects':[{'subject':'éé','value_uri':'urn:a'}]}):
                reader.check_subject_metadata(facts)
            for facts in ({'keywords':['a','b']},{'keywords':['ééé']},
                          {'subjects':[{'subject':'ééé'}]},{'subjects':[{'subject':'a','value_uri':'urn:aaaaa'}]}):
                with self.subTest(facts=facts),self.assertRaises(AssetError):reader.check_subject_metadata(facts)

    def test_subject_fields_language_and_literal_provenance_are_consumed(self):
        changed=altered('source.work-subjects',fields=('subject','language'),language_pattern=r'fr\Z')
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            reader=isolated(subject_metadata)
            reader.check_subject_metadata({'subjects':[{'subject':'Same literal label','language':'fr'}]})
            for value in ({'subject':'Topic','language':'en'},{'subject':'Topic','classification_code':'001'}):
                with self.subTest(value=value),self.assertRaises(AssetError):reader.check_subject_metadata({'subjects':[value]})
        facts={'keywords':['Case','case'],'subjects':[{'subject':'Same *literal* label','subject_scheme':'One'},
            {'subject':'Same *literal* label','subject_scheme':'Two'}]}
        original=deepcopy(facts);subject_metadata.check_subject_metadata(facts);self.assertEqual(original,facts)

    def test_subject_uri_component_grammars_and_hostname_schemes_are_consumed(self):
        cases=(('uri_pattern',r'urn:[a-z]+\Z','https://example.test/a','urn:term'),
            ('registered_name_pattern',r'allowed[.]test','https://blocked.test/a','https://allowed.test/a'),
            ('userinfo_pattern',r'public\Z','custom://user@example.test/a','custom://public@example.test/a'),
            ('path_pattern',r'/allowed\Z','https://example.test/blocked','https://example.test/allowed'),
            ('query_fragment_pattern',r'allowed\Z','https://example.test/a?blocked#allowed','https://example.test/a?allowed#allowed'))
        for parameter,pattern,bad,good in cases:
            self.assertTrue(subject_metadata.absolute_subject_uri(bad))
            changed=altered('source.subject-uri',**{parameter:pattern})
            with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
                reader=isolated(subject_metadata)
                self.assertFalse(reader.absolute_subject_uri(bad));self.assertTrue(reader.absolute_subject_uri(good))
        changed=altered('source.subject-uri',hostname_required_schemes=('urn',))
        with patch.dict(OBLIGATIONS,{changed.identifier:changed}):
            self.assertFalse(isolated(subject_metadata).absolute_subject_uri('urn:term'))
        for uri in ('https:/missing-host','urn:bad%GG','https://user@other@example.test/a','https://[::1]extra/a'):
            self.assertFalse(subject_metadata.absolute_subject_uri(uri))


if __name__=='__main__':unittest.main()
