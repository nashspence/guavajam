"""Externally selected identities and trust authenticate exact retained statement bytes."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tools"))
from guavajam.contracts.encoding import canonical,digest
from release_contract.authentication import verify,NAMESPACE,AuthenticationError


class ContractAuthenticationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root=Path(cls.temp.name);cls.key=cls.root/"release-key"
        subprocess.run(["ssh-keygen","-q","-t","ed25519","-N","","-C","original fixture","-f",str(cls.key)],
                       check=True,capture_output=True)
        public=cls.key.with_suffix(".pub").read_text()
        cls.policy=cls.root/"release-signers"
        cls.policy.write_text('maintainer namespaces="'+NAMESPACE+'" '+public)
        cls.publisher_policy=cls.root/"publisher-signers"
        cls.publisher_policy.write_text('maintainer namespaces="git" '+public)

    def setUp(self):
        self.directory=Path(self.enterContext(tempfile.TemporaryDirectory(dir=self.root)))
        self.bundle=self.directory/"candidate";self.bundle.mkdir()
        self.path=self.bundle/"RECORD.json"
        self.value={"schema":"original.authentication-fixture.v1","baseline":"a"*64,
                    "decisions":{"original.fact":"Reviewed original fixture."}}
        self.path.write_bytes(canonical(self.value))

    def sign(self,namespace=NAMESPACE):
        signature=self.path.with_suffix(".json.sig")
        if signature.exists():signature.unlink()
        subprocess.run(["ssh-keygen","-Y","sign","-f",str(self.key),"-n",namespace,str(self.path)],
                       check=True,capture_output=True)
        return signature

    def check(self,**changes):
        options={"expected_sha256":digest(canonical(self.value)),"allowed_signers":self.policy,
                 "principal":"maintainer","candidate_root":self.bundle}
        options.update(changes)
        return verify(self.path,self.path.with_suffix(".json.sig"),**options)

    def test_exact_authorized_statement_is_immutable_and_decoded_values_are_detached(self):
        self.sign();record=self.check()
        self.assertEqual(digest(canonical(self.value)),record.sha256)
        changed=record.value();changed["baseline"]="changed"
        self.assertEqual(self.value,record.value())
        self.assertEqual(canonical(self.value),record.raw)

    def test_changed_baseline_decision_or_artifact_identity_invalidates_authentication(self):
        self.sign()
        for field,value in (("baseline","b"*64),("decisions",{"other.fact":"Changed review."}),("artifact","c"*64)):
            changed=self.value|{field:value}
            self.path.write_bytes(canonical(changed))
            with self.subTest(field=field),self.assertRaises(AuthenticationError):self.check()

    def test_even_a_valid_new_signature_cannot_replace_an_independently_selected_baseline(self):
        self.path.write_bytes(canonical(self.value|{"baseline":"b"*64}));self.sign()
        with self.assertRaisesRegex(AuthenticationError,"immutable identity"):self.check()

    def test_publication_signature_and_publisher_policy_do_not_authorize_the_release_role(self):
        self.sign("git")
        with self.assertRaises(AuthenticationError):self.check()
        self.sign()
        with self.assertRaises(AuthenticationError):self.check(allowed_signers=self.publisher_policy)
        with self.assertRaises(AuthenticationError):self.check(principal="publisher")

    def test_candidate_shipped_policy_cannot_authorize_itself(self):
        self.sign();policy=self.bundle/"allowed-signers";policy.write_bytes(self.policy.read_bytes())
        with self.assertRaisesRegex(AuthenticationError,"candidate-supplied"):self.check(allowed_signers=policy)

    def test_policy_shipped_in_another_candidate_repository_is_excluded_explicitly(self):
        self.sign()
        publication=self.directory/"publication";publication.mkdir()
        policy=publication/"signers";policy.write_bytes(self.policy.read_bytes())
        with self.assertRaisesRegex(AuthenticationError,"candidate-supplied"):
            self.check(allowed_signers=policy,excluded_roots=(publication,))

    def test_changed_canonical_encoding_is_rejected_even_after_signing_it(self):
        for raw in (b" "+canonical(self.value),json.dumps(self.value).encode(),
                    b'{"schema":"one","schema":"two"}\n'):
            self.path.write_bytes(raw);self.sign()
            with self.subTest(raw=raw[:20]),self.assertRaises(AuthenticationError):
                self.check(expected_sha256=digest(raw))

    def test_missing_signature_missing_baseline_and_non_exact_external_selection_fail(self):
        with self.assertRaises(AuthenticationError):self.check()
        self.sign()
        for expected in (None,"latest","a"*40,"A"*64):
            with self.subTest(expected=expected),self.assertRaises(AuthenticationError):
                self.check(expected_sha256=expected)
        self.path.unlink()
        with self.assertRaises(AuthenticationError):self.check()

    def test_symlinked_statement_or_signature_is_not_accepted_as_retained_custody(self):
        signature=self.sign()
        retained=self.directory/"actual-signature"
        signature.rename(retained);signature.symlink_to(retained)
        with self.assertRaises(AuthenticationError):self.check()
        signature.unlink();retained.rename(signature)
        actual=self.directory/"actual-record";self.path.rename(actual);self.path.symlink_to(actual)
        with self.assertRaises(AuthenticationError):self.check()
