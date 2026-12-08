"""Signed source is accepted only when it carries the exact preparation and generated set."""
import copy
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/"tools"),str(ROOT/"tests/support")]
from workspace import PROJECTS,CONTRACT_RENDERER_NAME
sys.path.insert(0,str(PROJECTS[CONTRACT_RENDERER_NAME]/"src"))
from contract_binding_fixture import Fixture
from guavajam.contracts.encoding import canonical,digest
from guavajam_test_support.discovery_fixture import Publisher
from release_contract import preparation,publication


class ContractPublicationTests(unittest.TestCase):
    def setUp(self):
        self.root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.fixture=Fixture(self.root)
        self.prepared=self.fixture.prepare()
        self.publisher=Publisher(self.root/"publication",branch="main")
        self.fixture.copy_generated(self.publisher.repo)
        self.binding=self.publisher.repo/publication.BINDING
        self.binding.write_bytes(canonical(publication.binding(self.prepared)))
        self.edition=self.publisher.publish("Publish original prepared documentation")

    def verify(self,**changes):
        options={"ref":"refs/heads/main","allowed_signers":self.publisher.allowed_signers}
        edition=changes.pop("edition",self.edition)
        options.update(changes)
        return publication.verify(self.prepared,self.publisher.repo,edition,**options)

    def test_compact_binding_has_no_self_hash_future_release_or_duplicated_native_payload(self):
        binding=publication.binding(self.prepared)
        self.assertEqual({"schema","encoding","preparation_sha256"},set(binding))
        self.assertEqual(digest(canonical(self.prepared)),binding["preparation_sha256"])
        proof,catalog=self.verify()
        self.assertEqual(self.edition,proof["edition"])
        self.assertEqual(self.edition,catalog["editions"][-1]["revision"])
        self.assertEqual(digest(canonical(catalog)),proof["catalog_sha256"])
        self.assertEqual(self.prepared["generated_files"].keys(),
            {p for p in proof["source_files"] if p.startswith("content/supporting/")})
        self.assertNotIn(publication.BINDING,proof["source_files"])
        self.assertNotIn("ref",proof)

    def test_another_artifact_or_source_binding_requires_a_fresh_documentation_edition(self):
        for field in ("artifacts","software"):
            changed=copy.deepcopy(self.prepared)
            if field=="artifacts":changed["artifacts"][next(iter(changed["artifacts"]))]["sha256"]="a"*64
            else:changed["software"]["revision"]="a"*40
            with self.subTest(field=field),self.assertRaisesRegex(ValueError,"another exact preparation"):
                publication.verify(changed,self.publisher.repo,self.edition,ref="refs/heads/main",
                                   allowed_signers=self.publisher.allowed_signers)

    def test_missing_extra_and_changed_generated_documents_fail_even_with_valid_publisher_signatures(self):
        baseline=self.edition
        original=next(iter(self.prepared["generated_files"]))
        for change in ("missing","extra","changed"):
            self.publisher.git("reset","--hard",baseline);self.publisher.git("clean","-fd")
            path=self.publisher.repo/original
            if change=="missing":path.unlink()
            elif change=="extra":
                extra=self.publisher.repo/"content/supporting/extra.md"
                extra.write_bytes(path.read_bytes())
            else:path.write_bytes(path.read_bytes()+b'\n<a id="extra"></a>\n\nAnother paragraph.\n')
            self.edition=self.publisher.publish("Signed generated-source mutation")
            with self.subTest(change=change),self.assertRaises(ValueError):self.verify()

    def test_valid_signed_side_branch_unsigned_change_and_administrative_commit_are_not_accepted_editions(self):
        baseline=self.edition
        self.publisher.git("checkout","-qb","draft")
        self.binding.write_bytes(canonical(publication.binding(self.prepared))+b" ")
        draft=self.publisher.publish("Signed unaccepted draft")
        self.publisher.git("checkout","main")
        with self.assertRaisesRegex(ValueError,"latest accepted"):self.verify(edition=draft)
        (self.publisher.repo/"README.md").write_text("Administrative update.\n")
        self.publisher.git("add","README.md")
        self.publisher.git("-c","commit.gpgsign=false","commit","-qm","Administrative change")
        admin=self.publisher.git("rev-parse","HEAD")
        with self.assertRaisesRegex(ValueError,"latest accepted"):self.verify(edition=admin)
        self.assertEqual(baseline,self.verify()[0]["edition"])
        self.binding.write_bytes(canonical(publication.binding(self.prepared))+b" ")
        self.publisher.git("add","content")
        self.publisher.git("-c","commit.gpgsign=false","commit","-qm","Unsigned content change")
        with self.assertRaisesRegex(ValueError,"signed commit"):self.verify()

    def test_retained_catalog_rejects_rollback_and_unsigned_content_cannot_be_skipped(self):
        _,checkpoint=self.verify()
        self.binding.write_bytes(canonical(publication.binding(self.prepared))+b" ")
        self.edition=self.publisher.publish("Noncanonical binding")
        with self.assertRaises(ValueError):self.verify(previous=checkpoint)
        self.publisher.git("reset","--hard",self.publisher.revisions[0])
        with self.assertRaises(ValueError):self.verify(previous=checkpoint)

    def test_canonical_binding_and_external_trust_are_required_without_executing_candidate_code(self):
        marker=self.root/"candidate-executed"
        (self.publisher.repo/"mise.toml").write_text('[hooks]\nenter = "touch '+str(marker)+'"\n')
        self.publisher.git("add","mise.toml")
        (self.publisher.repo/"content/evil.py").write_text("raise RuntimeError('candidate must remain inert')\n")
        self.edition=self.publisher.publish("Inert candidate files")
        self.verify()
        self.assertFalse(marker.exists())
        policy=self.publisher.repo/"candidate-signers"
        policy.write_bytes(self.publisher.allowed_signers.read_bytes())
        with self.assertRaisesRegex(ValueError,"independent"):self.verify(allowed_signers=policy)
        self.binding.write_bytes(canonical(publication.binding(self.prepared))+b" ")
        self.edition=self.publisher.publish("Ambiguous compact binding")
        with self.assertRaises(ValueError):self.verify()

    def test_historical_verification_does_not_rerender_old_native_promises(self):
        with patch.object(preparation,"prepare",side_effect=AssertionError("Must retain original bytes")):
            proof,_=self.verify()
        self.assertEqual(self.edition,proof["edition"])
