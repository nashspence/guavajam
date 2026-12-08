"""Required inventory is independent of reports and reconstructed from original data."""
import copy
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests/repository')]
from contract_binding_fixture import Fixture
from release_contract.requirements import declared_tests,registry,select,native_coverage


class ExecutionRequirementsTests(unittest.TestCase):
    def test_static_inventory_reads_declared_own_methods_without_import_or_execution(self):
        text='raise RuntimeError("must never execute")\nclass Original:\n def test_first(self): pass\n def helper(self): pass\nclass Another:\n def test_second(self): pass\n'
        self.assertEqual(['test_original.Original.test_first','test_original.Another.test_second'],declared_tests(text,'test_original'))

    def test_duplicate_conditional_and_async_declarations_fail_closed(self):
        sources=[
            'class Original:\n def test_first(self): pass\n def test_first(self): pass\n',
            'if enabled:\n class Original:\n  def test_first(self): pass\n',
            'class Original:\n if enabled:\n  def test_first(self): pass\n',
            'class Original:\n async def test_first(self): pass\n',
        ]
        for text in sources:
            with self.subTest(text=text),self.assertRaises(ValueError):declared_tests(text,'test_original')

    def test_inert_registry_rejects_executable_and_ambiguous_declarations(self):
        for text in [
            'import os\nBINDINGS={"profile":"guavajam.test-bindings.v1","families":{}}',
            'BINDINGS=__import__("os").environ',
            'BINDINGS={"profile":"guavajam.test-bindings.v1","profile":"guavajam.test-bindings.v1","families":{}}',
            'BINDINGS={"profile":"unknown","families":{}}',
        ]:
            with self.subTest(text=text),self.assertRaises((ValueError,TypeError)):registry(text)

    def test_current_and_original_selection_have_exact_independent_input_closures(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture=Fixture(Path(directory),behavior=True)
            first=select(fixture.source)
            original=select(fixture.source,revision=fixture.revision)
            self.assertEqual(first,original)
            inputs=first.sources['guavajam']
            self.assertIn('tests/guavajam/test_original.py',inputs)
            self.assertIn('tools/release_contract/bindings.py',first.tools)
            self.assertEqual(['test_original.Original.test_first','test_original.Original.test_second'],first.requirements['components']['guavajam']['tests'])

    def test_historical_selection_ignores_today_test_names_registry_and_checkout_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture=Fixture(Path(directory),behavior=True)
            original=select(fixture.source,revision=fixture.revision)
            for name in ('tests/guavajam/test_original.py','tools/release_contract/bindings.py'):
                path=fixture.source/name;path.write_text(path.read_text().replace('test_first','test_later'))
            changed=select(fixture.source)
            self.assertNotEqual(original.requirements,changed.requirements)
            self.assertNotEqual(original.sources,changed.sources)
            self.assertNotEqual(original.tools,changed.tools)
            with patch.object(unittest.TestLoader,'discover',side_effect=AssertionError('No old code imports')):
                self.assertEqual(original,select(fixture.source,revision=fixture.revision))

    def test_unknown_required_test_and_empty_component_cannot_qualify(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture=Fixture(Path(directory),behavior=True)
            path=fixture.source/'tools/release_contract/bindings.py'
            path.write_text(path.read_text().replace('test_first','test_missing'))
            with self.assertRaises(ValueError):select(fixture.source)
            path.write_text("BINDINGS={'profile':'guavajam.test-bindings.v1','families':{}}\n")
            (fixture.source/'tests/guavajam/test_original.py').write_text('# No tests declared.\n')
            with self.assertRaises(ValueError):select(fixture.source)

    def test_original_symlink_test_source_cannot_be_followed(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture=Fixture(Path(directory))
            path=fixture.source/'tests/guavajam/test_original.py'
            path.unlink();path.symlink_to('../../README.md')
            fixture.git('add','.')
            fixture.git('-c','commit.gpgsign=false','commit','-qm','Unsupported test symlink')
            with self.assertRaises(ValueError):select(fixture.source,revision=fixture.git('rev-parse','HEAD'))

    def test_native_promises_supply_the_coverage_denominator(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture=Fixture(Path(directory),behavior=True)
            selected=select(fixture.source).requirements
            native_coverage(selected,fixture.contract)
            for fault in ('missing','extra','duplicate'):
                value=copy.deepcopy(selected);families=value['components']['guavajam']['families']
                if fault=='missing':families.clear()
                elif fault=='extra':families['fixture']['obligations']['fixture.extra']=['test_original.Original.test_second']
                else:families['duplicate']=copy.deepcopy(families['fixture'])
                with self.subTest(fault=fault),self.assertRaises(ValueError):native_coverage(value,fixture.contract)

    def test_actual_core_associations_match_independently_read_native_obligations(self):
        from release_contract.installed import inputs
        from release_contract.behavior import read_obligations
        _,_,obligations=inputs()
        requirements=select(ROOT,components={'guavajam'}).requirements
        native={'components':{'guavajam':{'native':[read_obligations(obligations)]}}}
        native_coverage(requirements,native)
        associated={identity for family in requirements['components']['guavajam']['families'].values()
                    for identity in family['obligations']}
        self.assertEqual(set(obligations),associated)

    def test_retained_profile_has_no_observation_selected_inventory(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture=Fixture(Path(directory))
            selected=select(fixture.source).requirements
            matrix=copy.deepcopy(fixture.matrix)
            observed=matrix['executions']['guavajam']['test_execution']
            observed['tests'].pop('test_original.Original.test_second');observed['tests_run']-=1
            from release_contract.evidence import verify_matrix
            with self.assertRaises(ValueError):
                verify_matrix(matrix,inventory=matrix['artifacts'],required_components=set(selected['components']),
                    expected_sources=fixture.selection.sources,expected_tools=fixture.selection.tools,
                    expected_observations=matrix['native_observations'],expected_requirements=selected)
