"""Real signed records require exact external predecessor selection and retained original bytes."""
import copy
from pathlib import Path
import subprocess
import shutil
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
from release_contract import authentication,preparation,publication,record,decisions
from release_contract.custody import Custody,inspect
from release_contract.scope import check_source


class ReleaseRecordTests(unittest.TestCase):
    def setUp(self):
        self.root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.fixture=Fixture(self.root,behavior=True,schema=True)
        self.schema_usage=[{'component':'guavajam','root':'urn:fixture:source:v1','directions':['accepted-input']}]
        self.scope=check_source(self.fixture.source)
        self.prepared=self.fixture.prepare()
        self.publisher=Publisher(self.root/"publisher",branch="main")
        self.fixture.copy_generated(self.publisher.repo)
        (self.publisher.repo/publication.BINDING).write_bytes(canonical(publication.binding(self.prepared)))
        self.publisher.publish("Bind original prepared fixture")
        self.key=self.root/"release-key"
        subprocess.run(["ssh-keygen","-q","-t","ed25519","-N","","-f",str(self.key)],check=True,capture_output=True)
        self.release_signers=self.root/"release-signers"
        self.release_signers.write_text('release namespaces="'+authentication.NAMESPACE+'" '+self.key.with_suffix(".pub").read_text())
        self.initial=record.Initial("Original disposable selected-native fixture.")
        self.old=self.retain("old")
        shutil.copytree(self.fixture.artifacts,self.root/"baseline-artifacts")
        shutil.copytree(self.fixture.bundle,self.root/"baseline-evidence")
        self.old=Custody(self.old.root,self.old.software,self.root/"baseline-artifacts",self.root/"baseline-evidence",self.old.repository)
        self.old_value=self.assemble(self.old,self.initial)
        self.old_hash=self.sign(self.old,self.old_value)
        self.previous=record.Previous(self.old_hash,self.old)
        manuscript=self.publisher.repo/"content/manuscript.md"
        manuscript.write_text(manuscript.read_text()+"\nA fresh exact candidate documentation edition.\n")
        self.publisher.publish("Qualify a later documentation edition")
        self.current=self.retain("current")
        self.value=self.assemble(self.current,self.previous)
        self.current_hash=self.sign(self.current,self.value)

    def retain(self,name):
        root=self.root/name;root.mkdir()
        edition=self.publisher.revisions[-1]
        proof,catalog=publication.verify(self.prepared,self.publisher.repo,edition,ref="refs/heads/main",
                                        allowed_signers=self.publisher.allowed_signers)
        for filename,value in (("PREPARATION.json",self.prepared),("PUBLICATION.json",proof),("CATALOG.json",catalog)):
            (root/filename).write_bytes(canonical(value))
        return Custody(root,self.fixture.source,self.fixture.artifacts,self.fixture.bundle,self.publisher.repo)

    def options(self):
        return {"scope":self.scope,"release_signers":self.release_signers,"principal":"release",
                "publisher_signers":self.publisher.allowed_signers}

    def assemble(self,selected,baseline,reviews=None,schema_usage=None):
        return record.assemble(selected,baseline=baseline,schema_usage=self.schema_usage if schema_usage is None else schema_usage,
                               reviews={} if reviews is None else reviews,**self.options())

    def sign(self,selected,value,*,key=None,namespace=authentication.NAMESPACE):
        path=selected.root/"RECORD.json";path.write_bytes(canonical(value))
        path.with_suffix(".json.sig").unlink(missing_ok=True)
        subprocess.run(["ssh-keygen","-Y","sign","-f",str(key or self.key),"-n",namespace,str(path)],
                       check=True,capture_output=True)
        return digest(canonical(value))

    def verify(self,**changes):
        options=self.options()|{"baseline":self.previous,"expected_sha256":self.current_hash}
        options.update(changes)
        return record.verify(self.current,**options)

    def test_authenticated_record_transitively_binds_one_preparation_publication_baseline_and_review(self):
        authenticated=self.verify()
        self.assertEqual(self.current_hash,authenticated.sha256)
        self.assertEqual(self.value,authenticated.value())
        self.assertEqual(self.old_hash,self.value["baseline"])
        self.assertEqual(digest(canonical(self.prepared)),self.value["preparation_sha256"])
        self.assertEqual("selected-native-subjects",self.value["qualification_scope"])
        self.assertEqual(self.value["compatibility"]["before"],self.prepared["contract"])

    def test_explicit_initial_contract_is_valid_but_missing_selection_is_never_a_fallback(self):
        result=record.verify(self.old,expected_sha256=self.old_hash,baseline=self.initial,**self.options())
        self.assertIsNone(result.value()["baseline"])
        with self.assertRaisesRegex(ValueError,"explicit initial"):self.assemble(self.current,None)
        with self.assertRaises(ValueError):self.verify(baseline=None)
        with self.assertRaises(ValueError):self.verify(baseline=record.Initial("Wrongly discard accepted history."))

    def test_replaced_or_unavailable_selected_predecessor_cannot_become_an_initial_release(self):
        with self.assertRaises(ValueError):self.verify(baseline=record.Previous("a"*64,self.old))
        (self.old.root/"RECORD.json").unlink()
        with self.assertRaises(ValueError):self.verify()

    def test_changed_authenticated_baseline_and_review_bytes_fail_even_with_a_new_valid_signature(self):
        value=copy.deepcopy(self.value);value["baseline"]="a"*64
        changed=self.sign(self.current,value)
        with self.assertRaises(ValueError):self.verify()
        with self.assertRaisesRegex(ValueError,"independently selected"):self.verify(expected_sha256=changed)
        value=copy.deepcopy(self.value)
        value["compatibility"]["decisions"]["b"*64]={"before":self.prepared["contract"]["normative"],
            "after":self.prepared["contract"]["normative"],"identities":[["unowned","fact"]],"rationale":"Not a required review."}
        changed=self.sign(self.current,value)
        with self.assertRaises(ValueError):self.verify(expected_sha256=changed)

    def test_deleted_or_changed_actual_baseline_artifacts_are_not_preservation(self):
        path=next(self.old.artifacts.glob("guavajam*.whl"));raw=path.read_bytes()
        path.unlink()
        with self.assertRaises(ValueError):self.verify()
        path.write_bytes(raw+b"changed")
        with self.assertRaises(ValueError):self.verify()

    def test_retained_native_execution_catalog_and_preparation_bytes_are_required(self):
        for path in (self.old.evidence/"CONTRACT.json",self.old.evidence/"MATRIX.json",
                     self.old.root/"CATALOG.json",self.old.root/"PREPARATION.json"):
            raw=path.read_bytes();path.unlink()
            with self.subTest(name=path.name),self.assertRaises(ValueError):self.verify()
            path.write_bytes(raw)

    def test_missing_original_source_objects_are_not_replaced_by_a_current_checkout(self):
        empty=self.root/"empty-software";empty.mkdir()
        subprocess.run(["git","init","-q",str(empty)],check=True,capture_output=True)
        selected=Custody(self.old.root,empty,self.old.artifacts,self.old.evidence,self.old.repository)
        with self.assertRaises(ValueError):self.verify(baseline=record.Previous(self.old_hash,selected))

    def test_current_source_checkout_changes_do_not_rewrite_historical_object_identity(self):
        self.fixture.write("README.md","Uncommitted later software.\n")
        retained=inspect(self.old,scope=self.scope,publisher_signers=self.publisher.allowed_signers)
        self.assertEqual(self.fixture.revision,retained["preparation"]["software"]["revision"])
        self.verify()

    def test_historical_verification_never_rebuilds_or_rerenders_original_promises(self):
        with patch.object(preparation,"prepare",side_effect=AssertionError("No historical regeneration")):
            self.verify()
        old=inspect(self.old,scope=self.scope,publisher_signers=self.publisher.allowed_signers)
        self.assertNotEqual(self.publisher.revisions[-1],old["publication"]["edition"])

    def test_later_signed_record_renames_tests_while_original_authenticated_requirements_still_verify(self):
        from release_contract.requirements import select
        old_revision=self.fixture.revision
        previous=record.Previous(self.current_hash,self.current)
        original_record=(self.old.root/"RECORD.json").read_bytes()
        original_matrix=(self.old.evidence/"MATRIX.json").read_bytes()
        for name in ("tests/guavajam/test_original.py","renderer/tests/test_original.py",
                     "tools/release_contract/bindings.py"):
            path=self.fixture.source/name
            path.write_text(path.read_text().replace("test_first","test_renamed"))
        self.fixture.git("add",".")
        self.fixture.git("-c","commit.gpgsign=false","commit","-qm","Rename the later fixture test association")
        self.fixture.revision=self.fixture.git("rev-parse","HEAD")
        old=select(self.fixture.source,revision=old_revision).requirements
        new=select(self.fixture.source).requirements
        self.assertNotEqual(old,new)
        self.assertEqual(["test_original.Original.test_first"],old["components"]["guavajam"]["families"]["fixture"]["obligations"]["fixture.bound"])
        self.assertEqual(["test_original.Original.test_renamed"],new["components"]["guavajam"]["families"]["fixture"]["obligations"]["fixture.bound"])
        self.fixture.qualify_evidence(self.root/"renamed-evidence")
        self.prepared=self.fixture.prepare()
        self.fixture.copy_generated(self.publisher.repo)
        (self.publisher.repo/publication.BINDING).write_bytes(canonical(publication.binding(self.prepared)))
        manuscript=self.publisher.repo/"content/manuscript.md"
        manuscript.write_text(manuscript.read_text()+"\nA later original fixture with renamed conformance.\n")
        self.publisher.publish("Bind the later exact requirements")
        latest=self.retain("renamed-current")
        latest_value=self.assemble(latest,previous)
        latest_hash=self.sign(latest,latest_value)
        with patch.object(unittest.TestLoader,"discover",side_effect=AssertionError("No historical test imports")), \
             patch.object(preparation,"prepare",side_effect=AssertionError("No historical regeneration")):
            accepted=record.verify(self.old,expected_sha256=self.old_hash,baseline=self.initial,**self.options())
            self.assertEqual(self.old_hash,accepted.sha256)
            accepted=record.verify(latest,expected_sha256=latest_hash,baseline=previous,**self.options())
            self.assertEqual(latest_hash,accepted.sha256)
        self.assertEqual(original_record,(self.old.root/"RECORD.json").read_bytes())
        self.assertEqual(original_matrix,(self.old.evidence/"MATRIX.json").read_bytes())

    def test_old_signed_editions_remain_verifiable_after_the_publication_branch_advances(self):
        old=inspect(self.old,scope=self.scope,publisher_signers=self.publisher.allowed_signers)
        new=inspect(self.current,scope=self.scope,publisher_signers=self.publisher.allowed_signers)
        self.assertNotEqual(old["publication"]["edition"],new["publication"]["edition"])
        self.assertNotIn("ref",old["publication"])
        self.assertEqual(self.old_hash,self.value["baseline"])
        with self.assertRaisesRegex(ValueError,"fresh exact documentation"):
            self.assemble(self.old,record.Previous(self.old_hash,self.old))

    def test_trusted_signed_fork_cannot_discard_the_predecessor_accepted_catalog(self):
        self.publisher.git("reset","--hard",self.publisher.revisions[0])
        self.fixture.copy_generated(self.publisher.repo)
        (self.publisher.repo/publication.BINDING).write_bytes(canonical(publication.binding(self.prepared)))
        self.publisher.publish("Trusted signed fork omitting the accepted predecessor")
        fork=self.retain("fork")
        with self.assertRaises(ValueError):self.assemble(fork,self.previous)

    def test_publisher_signing_role_and_candidate_shipped_trust_cannot_authorize_release_records(self):
        self.sign(self.current,self.value,key=self.publisher.key,namespace="git")
        with self.assertRaises(ValueError):self.verify()
        self.sign(self.current,self.value)
        candidate=self.current.root/"candidate-release-signers"
        candidate.write_bytes(self.release_signers.read_bytes())
        with self.assertRaisesRegex(ValueError,"own trust"):self.verify(release_signers=candidate)
        candidate=self.current.root/"candidate-publisher-signers"
        candidate.write_bytes(self.publisher.allowed_signers.read_bytes())
        with self.assertRaisesRegex(ValueError,"own trust"):self.verify(publisher_signers=candidate)

    def test_malformed_or_overclaiming_record_and_inconsistent_initial_identity_are_rejected(self):
        for change in (lambda v:v.update(qualification_scope="complete-release"),
                       lambda v:v.update(release_authorized=True),
                       lambda v:v.update(schema_usage="automatic"),
                       lambda v:v.update(baseline="latest")):
            value=copy.deepcopy(self.value);change(value)
            changed=self.sign(self.current,value)
            with self.subTest(keys=list(value)),self.assertRaises(ValueError):self.verify(expected_sha256=changed)
        value=copy.deepcopy(self.old_value);value["compatibility"]["contract"]["normative"]="a"*64
        selected=self.sign(self.old,value)
        with self.assertRaises(ValueError):
            record.authenticated_inputs(self.old,expected_sha256=selected,**self.options())

    def test_signed_predecessor_uses_its_original_schema_associations_after_new_policy(self):
        original=(self.old.root/'RECORD.json').read_bytes()
        selected=[{'component':'guavajam','root':'urn:fixture:source:v1','directions':['emitted-output']}]
        plan=decisions.comparison(self.fixture.contract,self.fixture.contract,scope=self.scope,
            previous_usage=self.old_value['schema_usage'],current_usage=selected)
        self.assertEqual('unchanged',plan['comparison']['semantic_status'])
        self.assertEqual({'schema-usage'},{item['kind'] for item in plan['required'].values()})
        reviews={key:{'before':plan['comparison']['before']['normative'],
                      'after':plan['comparison']['after']['normative'],'identities':item['identities'],
                      'rationale':'Review the explicit use of this original structural fixture.'}
                 for key,item in plan['required'].items()}
        value=self.assemble(self.current,self.previous,reviews=reviews,schema_usage=selected)
        current_hash=self.sign(self.current,value)
        record.verify(self.current,expected_sha256=current_hash,baseline=self.previous,**self.options())
        record.verify(self.old,expected_sha256=self.old_hash,baseline=self.initial,**self.options())
        self.assertEqual(original,(self.old.root/'RECORD.json').read_bytes())
        # Reinterpreting either side under today's policy cannot reuse that review.
        value['schema_usage']=copy.deepcopy(self.schema_usage)
        changed=self.sign(self.current,value)
        with self.assertRaises(ValueError):self.verify(expected_sha256=changed)

    def test_signed_associations_cannot_omit_or_invent_native_schema_subjects(self):
        for associations in ([],[{'component':'guavajam','root':'urn:fixture:other:v1','directions':['accepted-input']}]):
            value=copy.deepcopy(self.value);value['schema_usage']=associations
            changed=self.sign(self.current,value)
            with self.subTest(associations=associations),self.assertRaises(ValueError):
                self.verify(expected_sha256=changed)
