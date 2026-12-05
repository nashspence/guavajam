"""Real signed histories and physical reader corruption, independent of its inventories."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/"tools"),str(ROOT/"tests/support")]
from workspace import GENERATOR_NAME,PROJECTS
sys.path.insert(0,str(PROJECTS[GENERATOR_NAME]/"src"))
from a_guavajam_static_website_generator.site import build_site
from guavajam.contracts.encoding import digest
from guavajam.publication_commit import citation,verify
from guavajam.publication_protocol import discover
from guavajam_test_support.discovery_fixture import Publisher
from release_contract.reader import inventory,read_json,verify_site


class ContractReaderTests(unittest.TestCase):
    def setUp(self):
        self.root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.publisher=Publisher(self.root/"publisher",branch="main")
        self.name="content/supporting/spec-behavior-"+("a"*64)+".md"
        self.document=self.publisher.repo/self.name
        self.document.parent.mkdir()
        self.document.write_text("---\ntitle: Original native obligation\nmetadata:\n  type: spec\n"
            "  spec-type: behavior\n  basis: generated\n  component: guavajam\n---\n\n"
            '<a id="metadata"></a>\n\n<a id="claim"></a>\n\nAn original observable promise.\n')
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
        result=self.check()
        self.assertEqual(3,result["editions"])
        self.assertEqual(3,result["restored_bundles"])
        self.assertEqual(5,result["source_documents"])
        old=self.site/"editions"/self.first/"read"/self.cited.relative_to(self.reader)
        self.assertEqual(self.original,read_json(old))
        self.assertEqual(self.refs,self.publisher.git("show-ref"))
        self.assertEqual("",self.publisher.git("status","--porcelain"))

    def test_rehashed_missing_anchor_and_wrong_passage_citation_fail(self):
        original=self.html.read_bytes()
        self.html.write_bytes(original.replace(b'id="claim"',b'id="other"'))
        self.rehash()
        with self.assertRaises(ValueError):self.check()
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
