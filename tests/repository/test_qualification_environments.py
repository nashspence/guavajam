"""Phase-local reuse keeps exact inputs, subprocesses and owner isolation."""
from contextlib import contextmanager
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from workspace import CONTRACT_RENDERER_NAME,GENERATOR_NAME,EXTRACTOR_NAME
from release_contract import qualification
from guavajam.contracts.encoding import canonical


class QualificationEnvironmentTests(unittest.TestCase):
    def setUp(self):
        self.root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.source=self.root/'source';self.source.mkdir()
        self.environments=[];self.commands=[]

    def environment(self):
        root=self.root/('environment-'+str(len(self.environments)))
        (root/'bin').mkdir(parents=True)
        python=root/'bin/python';python.write_bytes(b'original interpreter')
        (root/'installed.py').write_bytes(b'original installed input')
        self.environments.append(root)
        return python,{'QUALIFICATION_TEST':'isolated'}

    def fixture(self,owners=None):
        owners=owners or {'guavajam',CONTRACT_RENDERER_NAME,GENERATOR_NAME,EXTRACTOR_NAME}
        scope=SimpleNamespace(components=[SimpleNamespace(name=name,kind='python') for name in owners])
        memberships=[]
        @contextmanager
        def installed(artifacts,components):
            memberships.append(set(components))
            yield self.environment()
        def execute(command,**kwargs):
            self.assertTrue(kwargs['check']);self.assertEqual({'QUALIFICATION_TEST':'isolated'},kwargs['env'])
            self.commands.append(command)
            output=Path(command[command.index('--output')+1])
            if '--component' in command:
                output.write_bytes(canonical(command[command.index('--component')+1]))
            else:
                inputs=[json.loads(Path(command[index+2]).read_text())
                        for index,value in enumerate(command) if value=='--input']
                output.write_bytes(canonical(inputs))
        self.enterContext(patch('release_contract.scope.check_source',return_value=scope))
        self.enterContext(patch.object(qualification,'installed_environment',side_effect=installed))
        self.enterContext(patch.object(qualification,'_artifact_identity',return_value=('exact wheels',)))
        run=self.enterContext(patch.object(qualification.subprocess,'run',side_effect=execute))
        return memberships,run,execute

    def test_only_identical_pairs_share_a_phase_and_every_readout_has_a_fresh_subprocess(self):
        memberships,_,_=self.fixture()
        owners={'guavajam',CONTRACT_RENDERER_NAME,GENERATOR_NAME,EXTRACTOR_NAME}
        result=qualification.fresh_native_observation(self.source,self.root)
        self.assertEqual(sorted(owners),result)
        self.assertEqual([{'guavajam',EXTRACTOR_NAME},{'guavajam',GENERATOR_NAME},
                          {'guavajam',CONTRACT_RENDERER_NAME}],memberships)
        self.assertEqual(5,len(self.commands))
        self.assertTrue(all(command[1:3]==['-I','-B'] for command in self.commands))
        executables=[command[0] for command in self.commands]
        self.assertEqual(3,len(set(executables)))
        self.assertEqual([executables[-1]]*3,executables[-3:])
        self.assertTrue(self.commands[-1][3].endswith('/join_native_inputs.py'))
        first=set(executables)
        qualification.fresh_native_observation(self.source,self.root)
        self.assertEqual(6,len(memberships))
        self.assertTrue(first.isdisjoint(command[0] for command in self.commands[5:]))

    def test_mutated_shared_installation_stops_before_a_later_readout_or_join(self):
        _,run,execute=self.fixture({'guavajam',CONTRACT_RENDERER_NAME})
        def mutate(command,**kwargs):
            execute(command,**kwargs)
            (Path(command[0]).parent.parent/'installed.py').write_bytes(b'substituted input')
        run.side_effect=mutate
        with self.assertRaisesRegex(ValueError,'installed inputs changed'):
            qualification.fresh_native_observation(self.source,self.root)
        self.assertEqual(1,run.call_count)

    def test_prepared_artifact_mutation_is_rejected_at_the_command_boundary(self):
        _,run,execute=self.fixture({'guavajam',CONTRACT_RENDERER_NAME})
        identity=qualification._artifact_identity
        def mutate(command,**kwargs):
            execute(command,**kwargs);identity.return_value=('changed wheels',)
        run.side_effect=mutate
        with self.assertRaisesRegex(ValueError,'prepared artifacts changed'):
            qualification.fresh_native_observation(self.source,self.root)
        self.assertEqual(1,run.call_count)

    def test_installed_membership_content_modes_and_bytecode_are_not_ignored(self):
        for fault in ('content','addition','removal','mode','bytecode','interpreter'):
            with self.subTest(fault=fault):
                python,env=self.environment();root=python.parent.parent
                original=qualification._environment_identity(root)
                if fault=='content':(root/'installed.py').write_bytes(b'changed')
                elif fault=='addition':(root/'unexpected.py').write_bytes(b'added')
                elif fault=='removal':(root/'installed.py').unlink()
                elif fault=='mode':(root/'installed.py').chmod(0o700)
                elif fault=='bytecode':(root/'installed.pyc').write_bytes(b'compiled replacement')
                else:python.write_bytes(b'changed interpreter')
                with patch.object(qualification,'_artifact_identity',return_value=('wheels',)),\
                        patch.object(qualification.subprocess,'run') as run:
                    with self.assertRaisesRegex(ValueError,'installed inputs changed'):
                        qualification._native_command(python,env,original,self.root,('wheels',),['observer.py'])
                run.assert_not_called()

    def test_external_interpreter_bytes_and_modes_are_bound_without_traversing_external_directories(self):
        python,_=self.environment();root=python.parent.parent
        external=self.root/'external-python';external.write_bytes(b'interpreter')
        python.unlink();python.symlink_to(external)
        original=qualification._environment_identity(root)
        external.write_bytes(b'changed interpreter')
        self.assertNotEqual(original,qualification._environment_identity(root))
        original=qualification._environment_identity(root);external.chmod(0o700)
        self.assertNotEqual(original,qualification._environment_identity(root))
        (root/'lib64').symlink_to(root/'bin',target_is_directory=True)
        qualification._environment_identity(root)
        (root/'outside').symlink_to(self.source,target_is_directory=True)
        with self.assertRaisesRegex(ValueError,'external installed environment directory'):
            qualification._environment_identity(root)

    def test_environment_identity_has_finite_byte_and_membership_limits(self):
        python,_=self.environment();root=python.parent.parent
        for name,bound in (('_MAX_ENVIRONMENT_BYTES',1),('_MAX_ENVIRONMENT_ENTRIES',1)):
            with self.subTest(bound=name),patch.object(qualification,name,bound):
                with self.assertRaisesRegex(ValueError,'finite .* profile'):
                    qualification._environment_identity(root)

    def test_failed_observation_does_not_attempt_the_next_readout_or_join(self):
        _,run,_=self.fixture({'guavajam',CONTRACT_RENDERER_NAME})
        run.side_effect=subprocess.CalledProcessError(1,['observer'])
        with self.assertRaises(subprocess.CalledProcessError):
            qualification.fresh_native_observation(self.source,self.root)
        self.assertEqual(1,run.call_count)

    def test_missing_core_or_renderer_is_not_silently_added_to_the_native_inventory(self):
        _,run,_=self.fixture({GENERATOR_NAME})
        with self.assertRaisesRegex(ValueError,'core and renderer owners'):
            qualification.fresh_native_observation(self.source,self.root)
        run.assert_not_called()


if __name__=='__main__':unittest.main()
