"""Native verification records and citations preserve exact source and draft boundaries."""
from dataclasses import replace
from pathlib import Path
import unittest
from unittest.mock import patch

from guavajam import publication_commit
from guavajam.contracts.publication import OBLIGATIONS
from guavajam.contracts.source import OBLIGATIONS as SOURCE_OBLIGATIONS
from test_source_contracts import altered as altered_source
import test_signed_commit_publication as signed_publication


def altered(identity,**values):
    item=OBLIGATIONS[identity]
    assert values.keys()<=dict(item.parameters).keys()
    return replace(item,parameters=tuple((key,values.get(key,value)) for key,value in item.parameters))


class SourceCitationContractTests(unittest.TestCase):
    def signed(self,*,supporting=False,media=True):
        fixture=signed_publication.PublicationCommitTests('test_commit_and_source_path_are_canonical_not_url_or_tag')
        self.addCleanup(fixture.doCleanups);fixture.setUp()
        if supporting:
            source=fixture.repo/'content/supporting/note.md';source.parent.mkdir()
            source.write_text('---\ntitle: Reviewed evidence\n---\n\n<a name="claim"></a>\n\nA reviewed claim.\n')
        if not media:
            source=fixture.repo/'content/manuscript.md'
            source.write_text('---\nschema: guavajam.work.v1\ntitle: Plain notes\nauthor: Fixture Author\nlanguage: en\nrights: all-rights-reserved\n---\n\n<a id="claim"></a>\n## Claim\n\nAn ordinary source claim.\n')
        if supporting or not media:fixture._sign('Review source evidence')
        return fixture

    def test_signed_source_record_is_exact_and_offline_flags_do_not_claim_delivery(self):
        fixture=self.signed(supporting=True);record=fixture._verify()
        self.assertEqual(set(OBLIGATIONS['publication.verified-source'].parameter('record_fields')),set(record))
        self.assertEqual(fixture.signed,record['revision'])
        self.assertEqual({'content/supporting/note.md':'Reviewed evidence'},record['document_titles'])
        self.assertEqual(['claim'],record['documents']['content/supporting/note.md'])
        self.assertEqual(record['anchors'],record['documents'][record['manuscript']])
        self.assertFalse(record['assets_verified']);self.assertFalse(record['media_verified'])
        (fixture.repo/'content/supporting/note.md').write_text('Mutable checkout is unrelated.\n')
        self.assertEqual(record,fixture._verify())
        plain=self.signed(media=False)._verify()
        self.assertFalse(plain['assets_verified']);self.assertTrue(plain['media_verified']);self.assertEqual([],plain['media'])

    def test_shared_markdown_byte_limit_applies_to_commit_source_reads(self):
        fixture=self.signed();size=(fixture.repo/'content/manuscript.md').stat().st_size
        for maximum,valid in ((size,True),(size-1,False)):
            item=altered_source('source.markdown-bytes',maximum_bytes=maximum)
            with patch.dict(SOURCE_OBLIGATIONS,{item.identifier:item}):
                if valid:self.assertEqual('content/manuscript.md',publication_commit.commit_identity(fixture.repo,fixture.signed)[0])
                else:
                    with self.assertRaisesRegex(publication_commit.PublicationError,'exceeds limit'):
                        publication_commit.commit_identity(fixture.repo,fixture.signed)

    def test_record_bibliography_and_media_selectors_are_native(self):
        fixture=self.signed()
        fields=tuple(key for key in OBLIGATIONS['publication.verified-source'].parameter('record_fields') if key!='message')
        item=altered('publication.verified-source',record_fields=fields,
            bibliographic_fields=('title',),media_fields=('id','transcript'))
        citation=altered('publication.source-citation',schema='controlled-citation',hash_algorithm='controlled-hash')
        with patch.dict(OBLIGATIONS,{item.identifier:item,citation.identifier:citation}):
            record=fixture._verify()
        self.assertEqual(set(fields),set(record));self.assertEqual({'title':'Recorded Notes'},record['citation_facts'])
        self.assertEqual([{'id':'field-audio','transcript':'#transcript'}],record['media'])
        self.assertEqual('controlled-citation',record['schema']);self.assertEqual('controlled-hash',record['hash_algorithm'])

    def test_error_report_budget_is_native_and_validation_precedes_assets(self):
        fixture=self.signed();item=altered('publication.verified-source',maximum_reported_errors=2)
        with patch.dict(OBLIGATIONS,{item.identifier:item}),\
             patch('guavajam.validate_sources.validate_repository',return_value=['first','second','excluded']),\
             patch('guavajam.verify_source_assets.verify_source_assets') as assets:
            with self.assertRaises(publication_commit.PublicationError) as failed:fixture._verify(online_media=True)
        self.assertEqual('published GFM violates GuavaJam conventions: first; second',str(failed.exception))
        assets.assert_not_called()

    def test_citation_requires_complete_v1_maps_and_exact_document_anchors(self):
        fixture=self.signed(supporting=True);record=fixture._verify();cite=publication_commit.citation
        result=cite(record,'claim','content/supporting/note.md')
        self.assertEqual('content/supporting/note.md',result['document']);self.assertEqual('claim',result['anchor'])
        self.assertNotIn('document',cite(record));self.assertNotIn('anchor',cite(record))
        for document,anchor in (('content/supporting/note.md','transcript'),('content/manuscript.md','claim'),('content/private.md',None)):
            with self.subTest(document=document,anchor=anchor),self.assertRaises(publication_commit.PublicationError):
                cite(record,anchor,document)
        for field in ('documents','document_titles','citation_facts','revision'):
            incomplete=dict(record);del incomplete[field]
            with self.subTest(field=field),self.assertRaises(publication_commit.PublicationError):cite(incomplete)
        for field,value in (('schema','unsupported'),('hash_algorithm','unsupported'),('documents',[]),('documents',{'content/manuscript.md':{}}),('document_titles',[])):
            with self.subTest(field=field),self.assertRaises(publication_commit.PublicationError):cite({**record,field:value})
        with self.assertRaises(publication_commit.PublicationError):cite({**record,'document_titles':{}},document='content/supporting/note.md')

    def test_native_citation_fields_grammar_and_provisional_label_are_consumed(self):
        fixture=self.signed(supporting=True);record=fixture._verify();cite=publication_commit.citation
        item=altered('publication.source-citation',identity_fields=('schema','revision','manuscript'),
            anchor_pattern='claim',provisional_label='Private draft specimen')
        with patch.dict(OBLIGATIONS,{item.identifier:item}):
            draft=cite(record,'claim','content/supporting/note.md',provisional=True)
            self.assertEqual({'schema','revision','manuscript','document','anchor','recommended_string'},set(draft))
            self.assertIn('Reviewed evidence. In Recorded Notes. Private draft specimen.',draft['recommended_string'])
            self.assertNotIn(record['published'],draft['recommended_string'])
            with self.assertRaisesRegex(publication_commit.PublicationError,'existing stable'):cite(record,'transcript')
        self.assertIn(record['published'],cite(record)['recommended_string'])
        self.assertIn('Unissued draft source',cite(record,provisional=True)['recommended_string'])


if __name__=='__main__':unittest.main()
