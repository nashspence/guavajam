"""Native signature policy constrains real SSH verification and bounded tool calls."""
from dataclasses import replace
import os
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from guavajam import trusted_git
from guavajam.asset_policy import AssetError
from guavajam.contracts.publication import OBLIGATIONS
from guavajam.contracts.source import OBLIGATIONS as SOURCE_OBLIGATIONS
from test_source_contracts import altered as altered_source
import test_signed_commit_publication as signed_publication
from test_signed_commit_publication import cmd


def altered(identity,**values):
    item=OBLIGATIONS[identity]
    assert values.keys()<=dict(item.parameters).keys()
    return replace(item,parameters=tuple((key,values.get(key,value)) for key,value in item.parameters))


class PublisherTrustContractTests(unittest.TestCase):
    def signed(self):
        fixture=signed_publication.PublicationCommitTests('test_commit_and_source_path_are_canonical_not_url_or_tag')
        self.addCleanup(fixture.doCleanups);fixture.setUp()
        return fixture

    def test_external_policy_byte_bound_is_native_and_exact_size_verifies_real_ssh(self):
        fixture=self.signed();size=fixture.allowed_signers.stat().st_size
        for maximum,valid in ((size,True),(size-1,False)):
            item=altered('publication.signature-policy',maximum_policy_bytes=maximum)
            with patch.dict(OBLIGATIONS,{item.identifier:item}):
                if valid:self.assertEqual('external-ssh-allowed-signers',trusted_git.verify_signature(fixture.repo,fixture.signed,**fixture.trust))
                else:
                    with self.assertRaisesRegex(AssetError,'external bounded authority'):trusted_git.verify_signature(fixture.repo,fixture.signed,**fixture.trust)

    def test_shared_revision_grammar_and_independent_policy_exclusivity_are_enforced(self):
        fixture=self.signed()
        item=altered_source('source.snapshot-boundary',object_identity_pattern=r'[0-9a-f]{64}')
        with patch.dict(SOURCE_OBLIGATIONS,{item.identifier:item}),self.assertRaisesRegex(AssetError,'full lowercase'):
            trusted_git.verify_signature(fixture.repo,fixture.signed,**fixture.trust)
        for values in ({},{**fixture.trust,'fingerprints':['A'*40]}):
            with self.subTest(policies=len(values)),self.assertRaisesRegex(AssetError,'exactly one'):
                trusted_git.verify_signature(fixture.repo,fixture.signed,**values)
        local=fixture.repo/'untrusted-policy';local.write_bytes(fixture.allowed_signers.read_bytes())
        with self.assertRaisesRegex(AssetError,'outside the publication'):
            trusted_git.verify_signature(fixture.repo,fixture.signed,allowed_signers=local)

    def test_fingerprint_grammar_and_exactly_one_matching_validsig_are_required(self):
        fingerprint='A'*40
        def result(value):return SimpleNamespace(returncode=0,stdout=b'',stderr=value)
        def line(value):return b'[GNUPG:] VALIDSIG '+value.encode()+b' metadata\n'
        with tempfile.TemporaryDirectory() as directory,patch.object(trusted_git,'verifier_arguments',return_value=[]),patch.object(trusted_git.subprocess,'run') as run:
            repo=Path(directory)
            run.return_value=result(line(fingerprint.lower()))
            self.assertEqual(fingerprint,trusted_git.verify_signature(repo,'a'*40,fingerprints=[fingerprint.lower()]))
            for raw in (b'',line(fingerprint)*2,line('B'*40),line('A'*41)):
                run.return_value=result(raw)
                with self.subTest(length=len(raw)),self.assertRaisesRegex(AssetError,'fingerprint'):
                    trusted_git.verify_signature(repo,'a'*40,fingerprints=[fingerprint])
            item=altered('publication.signature-policy',fingerprint_pattern=r'[0-9A-F]{64}')
            with patch.dict(OBLIGATIONS,{item.identifier:item}):
                with self.assertRaisesRegex(AssetError,'full trusted'):trusted_git.verify_signature(repo,'a'*40,fingerprints=[fingerprint])
                run.return_value=result(line('B'*64))
                self.assertEqual('B'*64,trusted_git.verify_signature(repo,'a'*40,fingerprints=['b'*64]))

    def test_program_mapping_and_ssh_minimum_trust_are_consumed_without_repository_programs(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);repo=root/'repo';repo.mkdir();program=root/'verifier';program.touch()
            item=altered('publication.verifier-invocation',programs=(('openpgp','qualified-gpg'),('ssh','qualified-keygen')),ssh_minimum_trust='marginal')
            with patch.dict(OBLIGATIONS,{item.identifier:item}),patch.object(trusted_git.shutil,'which',return_value=str(program)) as locate:
                args=trusted_git.verifier_arguments(repo,'ssh');locate.assert_called_once_with('qualified-keygen')
                self.assertIn('gpg.ssh.program='+str(program.resolve()),args);self.assertIn('gpg.minTrustLevel=marginal',args)
                locate.reset_mock();args=trusted_git.verifier_arguments(repo,'openpgp');locate.assert_called_once_with('qualified-gpg')
                self.assertIn('gpg.program='+str(program.resolve()),args);self.assertIn('gpg.openpgp.program='+str(program.resolve()),args)
                with self.assertRaisesRegex(AssetError,'format'):trusted_git.verifier_arguments(repo,'unknown')
            with patch.object(trusted_git.shutil,'which',return_value=None),self.assertRaisesRegex(AssetError,'not installed'):
                trusted_git.verifier_arguments(repo,'ssh')
            program=repo/'candidate-verifier';program.touch()
            with patch.object(trusted_git.shutil,'which',return_value=str(program)),self.assertRaisesRegex(AssetError,'source repository'):
                trusted_git.verifier_arguments(repo,'ssh')

    def test_native_deadline_and_output_bound_apply_to_real_signature_verification(self):
        fixture=self.signed();original_run=subprocess.run
        item=altered('publication.verifier-invocation',timeout_seconds=5)
        with patch.dict(OBLIGATIONS,{item.identifier:item}),patch.object(trusted_git.subprocess,'run',wraps=original_run) as run:
            self.assertEqual('external-ssh-allowed-signers',trusted_git.verify_signature(fixture.repo,fixture.signed,**fixture.trust))
            self.assertEqual(5,run.call_args.kwargs['timeout'])
            self.assertEqual(os.devnull,run.call_args.kwargs['env']['GIT_GRAFT_FILE'])
            self.assertIn('--no-replace-objects',run.call_args.args[0])
        item=altered('publication.verifier-invocation',maximum_output_bytes=1)
        with patch.dict(OBLIGATIONS,{item.identifier:item}),self.assertRaisesRegex(AssetError,'untrusted'):
            trusted_git.verify_signature(fixture.repo,fixture.signed,**fixture.trust)
        with patch.object(trusted_git.subprocess,'run',side_effect=subprocess.TimeoutExpired(['git'],1)),self.assertRaisesRegex(AssetError,'unavailable'):
            trusted_git.verify_signature(fixture.repo,fixture.signed,**fixture.trust)

    def test_native_ssh_signer_marker_and_override_preserve_real_independent_trust(self):
        fixture=self.signed();program=fixture.repo/'candidate-program'
        program.write_text('#!/bin/sh\nexit 1\n');program.chmod(0o700)
        cmd(fixture.repo,'git','config','gpg.ssh.program',str(program))
        cmd(fixture.repo,'git','config','gpg.program',str(program))
        item=altered('publication.verifier-invocation',ssh_signer_marker='controlled-external-policy')
        with patch.dict(OBLIGATIONS,{item.identifier:item}):
            self.assertEqual('controlled-external-policy',trusted_git.verify_signature(fixture.repo,fixture.signed,**fixture.trust))
        wrong=Path(fixture.temporary.name)/'wrong-signers';wrong.write_text('')
        with self.assertRaisesRegex(AssetError,'untrusted'):
            trusted_git.verify_signature(fixture.repo,fixture.signed,allowed_signers=wrong)


if __name__=='__main__':unittest.main()
