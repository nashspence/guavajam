"""Real signed histories and physical reader corruption, independent of its inventories."""
import json
import sqlite3
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/"tools"),str(ROOT/"tests/support")]
from workspace import GENERATOR_NAME,PROJECTS
sys.path.insert(0,str(PROJECTS[GENERATOR_NAME]/"src"))
from a_guavajam_static_website_generator.site import build_site
from guavajam.contracts.encoding import digest
from guavajam.publication_commit import citation,verify
from guavajam.publication_protocol import discover
from guavajam_test_support.discovery_fixture import Publisher
from release_contract import reader as reader_verifier
from release_contract.reader import MAX_CACHED_PAGES,Page,inventory,local_links,pages,read_json,verify_site


class ReaderPageTests(unittest.TestCase):
    def test_styles_and_scripts_cannot_supply_visible_metadata_but_literal_code_remains(self):
        page=Page(('<section id="metadata">Visible <style>'+('css-token '*100000)+
            '</style><script>invented metadata</script><strong>value</strong>'+
            '<pre>&lt;script&gt;literal code&lt;/script&gt;</pre></section>').encode())
        self.assertEqual('Visible value <script>literal code</script>',page.text_within('metadata'))
        self.assertLess(sum(map(len,page.text)),100)
        self.assertEqual({'metadata'},page.ids)

    def test_page_cache_is_bounded_and_each_edition_has_an_independent_lifetime(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            selected=root/'first.html';selected.write_text('<p id="original">Original</p>')
            first=pages();original=first(selected)
            self.assertIs(original,first(selected))
            for number in range(MAX_CACHED_PAGES+1):
                path=root/(str(number)+'.html');path.write_text('<p id="item">Item</p>')
                first(path)
                self.assertLessEqual(first.cache_info().currsize,MAX_CACHED_PAGES)
            self.assertIsNot(original,first(selected))
            second=pages()
            self.assertEqual(0,second.cache_info().currsize)
            self.assertIsNot(first(selected),second(selected))
            self.assertEqual({'original'},second(selected).ids)


    def test_every_fragment_is_checked_even_when_linked_pages_exceed_the_cache(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory).resolve();index=root/'index.html'
            names=[str(number)+'.html' for number in range(MAX_CACHED_PAGES+1)]
            for name in names:(root/name).write_text('<p id="anchor">Target</p>')
            index.write_text(''.join('<a href="'+name+'#anchor">Target</a>' for name in names))
            cache=pages()
            self.assertEqual(len(names),len(local_links(root,index,cache)))
            self.assertLessEqual(cache.cache_info().currsize,MAX_CACHED_PAGES)
            (root/names[0]).write_text('<p id="changed">Wrong target</p>')
            with self.assertRaisesRegex(ValueError,'exact source fragment'):
                local_links(root,index,cache)


class ContractReaderTests(unittest.TestCase):
    def setUp(self):
        self.root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.publisher=Publisher(self.root/"publisher",branch="main")
        self.name="content/supporting/spec-behavior-"+("a"*64)+".md"
        self.document=self.publisher.repo/self.name
        self.document.parent.mkdir()
        self.document.write_text("---\ntitle: Original native obligation\nabstract: A supporting abstract.\nmetadata:\n  type: spec\n"
            "  spec-type: behavior\n  basis: generated\n  component: guavajam\n  software version: [1.0.0, 1.1.0, 1.0.0]\n---\n\n"
            '<a id="metadata"></a>\n\n<a id="overview"></a>\n\n## A supporting heading\n\n'
            '<a id="claim"></a>\n\nAn original observable promise.\n\n'
            '<a id="example"></a>\n\n```markdown\n<a id="fictional"></a>\n## A code example\n```\n')
        self.first=self.publisher.publish("Review the original native output")
        self.original=citation(verify(self.publisher.repo,self.first,**self.publisher.trust,online_media=False),"claim",self.name)
        self.document.write_text(self.document.read_text().replace("An original observable promise.","A deliberately changed observable promise."))
        self.latest=self.publisher.publish("Review a later native output")
        self.catalog,_=discover(self.publisher.repo,ref="refs/heads/main",**self.publisher.trust)
        self.generated={self.name:digest(self.document.read_bytes())}
        self.publisher.git("switch","-c","private-draft")
        (self.publisher.repo/"private.txt").write_text("Private draft outside selected source ancestry.\n")
        self.publisher.git("add","private.txt");self.publisher.git("commit","-qm","Keep an unrelated private draft")
        self.private=self.publisher.git("rev-parse","HEAD")
        self.publisher.git("switch","main")
        self.refs=self.publisher.git("show-ref")
        self.site=self.root/"reader"
        build_site(self.publisher.repo,self.site,ref="refs/heads/main",**self.publisher.trust)
        self.reader=self.site/"editions"/self.latest/"read"
        self.html=self.reader/"supporting"/(Path(self.name).stem+".html")
        self.source=self.html.with_suffix(".gfm")
        self.cited=self.reader/"supporting"/(Path(self.name).stem+".cite")/"passage/claim.json"

    def check(self,**options):
        values={"catalog":self.catalog,"generated_files":self.generated,**self.publisher.trust}
        values.update(options)
        return verify_site(self.publisher.repo,self.site,**values)

    def rehash(self):
        # Rehashing cannot authorize a lost source fact, citation or download.
        for reader in self.site.glob("editions/*/read"):
            path=reader/"VIEW.json";view=read_json(path)
            view["files"]=inventory(reader,exclude=("VIEW.json",))
            path.write_text(json.dumps(view))
        path=self.site/"SITE.json";site=read_json(path)
        site["files"]=inventory(self.site,exclude=("SITE.json",))
        path.write_text(json.dumps(site))

    def test_original_citations_and_exact_source_survive_later_editions_and_private_drafts(self):
        caches=[]
        def edition_pages():
            cache=pages();caches.append(cache)
            return cache
        with mock.patch.object(reader_verifier,"pages",side_effect=edition_pages):
            result=self.check()
        self.assertEqual(result["editions"],len(caches))
        self.assertEqual(len(caches),len({id(cache) for cache in caches}))
        self.assertTrue(all(cache.cache_info().currsize<=MAX_CACHED_PAGES for cache in caches))
        self.assertEqual(3,result["editions"])
        self.assertEqual(3,result["restored_bundles"])
        self.assertEqual(5,result["source_documents"])
        self.assertEqual(2,result["search_documents"])
        self.assertEqual(2,result["metadata_documents"])
        self.assertEqual(2,result["contents_headings"])
        old=self.site/"editions"/self.first/"read"/self.cited.relative_to(self.reader)
        self.assertEqual(self.original,read_json(old))
        self.assertEqual(self.refs,self.publisher.git("show-ref"))
        self.assertEqual("",self.publisher.git("status","--porcelain"))

    def test_rehashed_missing_anchor_and_wrong_passage_citation_fail(self):
        original=self.html.read_bytes()
        self.html.write_bytes(original.replace(b'id="claim"',b'id="other"'))
        self.rehash()
        with self.assertRaises(ValueError):self.check()
        import re
        def remove_passage_download(match):
            tag=match.group(0)
            return tag.replace(b' download=""',b'').replace(b' download',b'') if b'passage/claim.json' in tag else tag
        changed=re.sub(rb'<a\b[^>]*>',remove_passage_download,original)
        self.assertNotEqual(original,changed)
        self.html.write_bytes(changed);self.rehash()
        with self.assertRaisesRegex(ValueError,"passage citation"):self.check()
        self.html.write_bytes(original)
        value=read_json(self.cited);value["revision"]=self.first
        self.cited.write_text(json.dumps(value));self.rehash()
        with self.assertRaises(ValueError):self.check()

    def test_rehashed_gfm_and_source_verification_records_do_not_override_committed_bytes(self):
        original=self.source.read_bytes()
        self.source.write_bytes(original+b"\nNot the signed source.\n");self.rehash()
        with self.assertRaises(ValueError):self.check()
        self.source.write_bytes(original)
        path=self.reader.parent/"SOURCE.json";record=read_json(path)
        record["tree"]="0"*40;path.write_text(json.dumps(record));self.rehash()
        with self.assertRaises(ValueError):self.check()

    def test_rehashed_bundle_for_an_earlier_edition_cannot_replace_current_source(self):
        bundle=self.reader.parent/"source.bundle"
        bundle.write_bytes((self.site/"editions"/self.first/"source.bundle").read_bytes())
        self.rehash()
        with self.assertRaisesRegex(ValueError,"another edition"):self.check()

    def test_rehashed_missing_document_navigation_and_static_discovery_fail(self):
        index=self.reader/"index.html";raw=index.read_bytes()
        index.write_bytes(raw.replace(b'href="documents.html"',b'href="contents.html"'));self.rehash()
        with self.assertRaisesRegex(ValueError,"supporting document navigation"):self.check()
        index.write_bytes(raw)
        directory=self.reader/"documents.html";raw=directory.read_bytes()
        target=("supporting/"+Path(self.name).stem+".html").encode()
        directory.write_bytes(raw.replace(target,b"index.html"));self.rehash()
        with self.assertRaisesRegex(ValueError,"discover every supporting document"):self.check()

    def change_search(self,sql):
        with sqlite3.connect(self.reader.parent/"search/documents.sqlite") as connection:
            connection.executescript(sql)
        self.rehash()

    def test_rehashed_missing_document_search_and_wrong_edition_scope_fail(self):
        database=self.reader.parent/"search/documents.sqlite";saved=database.read_bytes()
        for sql,diagnostic in [
                ("DELETE FROM documents", "discover every supporting document"),
                ("UPDATE metadata SET value='versions' WHERE key='scope'", "another source scope"),
                ("UPDATE editions SET revision='"+self.first+"'", "exact edition scope")]:
            with self.subTest(sql=sql):
                self.change_search(sql)
                with self.assertRaisesRegex(ValueError,diagnostic):self.check()
                database.write_bytes(saved);self.rehash()

    def test_rehashed_title_and_abstract_search_fields_must_match_signed_source(self):
        database=self.reader.parent/"search/documents.sqlite";saved=database.read_bytes()
        for sql in ("UPDATE documents SET title='Invented title'",
                    "UPDATE documents SET abstract='Invented abstract'",
                    "UPDATE documents SET fields_json='[]'",
                    "UPDATE documents SET url='index.html'"):
            with self.subTest(sql=sql):
                self.change_search(sql)
                with self.assertRaisesRegex(ValueError,"signed source fields"):self.check()
                database.write_bytes(saved);self.rehash()

    def test_rehashed_missing_metadata_field_or_categorical_value_fails(self):
        database=self.reader.parent/"search/documents.sqlite";saved=database.read_bytes()
        for sql,diagnostic in [
                ("DELETE FROM document_fields WHERE key='spec-type'","metadata field identities"),
                ("DELETE FROM document_facets WHERE key='software version' AND value='1.1.0'","categorical metadata values"),
                ("UPDATE document_facets SET value='invented' WHERE key='component'","categorical metadata values")]:
            with self.subTest(sql=sql):
                self.change_search(sql)
                with self.assertRaisesRegex(ValueError,diagnostic):self.check()
                database.write_bytes(saved);self.rehash()

    def test_rehashed_empty_full_text_index_cannot_be_hidden_by_unchanged_document_rows(self):
        self.change_search("INSERT INTO document_fts(document_fts,rowid,title,abstract) "
                           "SELECT 'delete',id,title,abstract FROM documents;")
        with self.assertRaisesRegex(ValueError,"absent from full-text search"):self.check()

    def test_rehashed_missing_contents_target_and_declared_metadata_presentation_fail(self):
        contents=self.html.with_suffix(".contents.html");saved=contents.read_bytes()
        target=(self.html.name+"#overview").encode()
        self.assertIn(target,saved)
        contents.write_bytes(saved.replace(target,(self.html.name+"#claim").encode()));self.rehash()
        with self.assertRaisesRegex(ValueError,"every signed document heading"):self.check()
        contents.write_bytes(saved)
        saved=self.html.read_bytes()
        self.assertIn(b">component</dt>",saved)
        for replacement in (b">invented-field</dt>",
                b">invented-field<script>component</script><style>component</style></dt>"):
            self.html.write_bytes(saved.replace(b">component</dt>",replacement));self.rehash()
            with self.assertRaisesRegex(ValueError,"declared metadata differs"):self.check()

    def test_unrecorded_files_symlinks_self_supplied_trust_and_wrong_generated_selection_fail(self):
        extra=self.site/"extra.txt";extra.write_text("Unrecorded output.\n")
        with self.assertRaises(ValueError):self.check()
        extra.unlink();extra.symlink_to(self.document)
        with self.assertRaises(ValueError):self.check()
        extra.unlink()
        policy=self.site/"candidate-signers";policy.write_bytes(self.publisher.allowed_signers.read_bytes())
        with self.assertRaisesRegex(ValueError,"own publisher trust"):self.check(allowed_signers=policy)
        policy.unlink()
        with self.assertRaises(ValueError):self.check(generated_files={self.name:"0"*64})


if __name__=="__main__":
    unittest.main()
