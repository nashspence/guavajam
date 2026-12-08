"""Optional native CLI inputs use their own owners and a declared converter obligation."""
from pathlib import Path
from importlib.metadata import EntryPoint,EntryPoints
from types import SimpleNamespace
import tomllib
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tools"))
from workspace import PYTHON_PROJECTS,GENERATOR_NAME,EXTRACTOR_NAME,CONTRACT_RENDERER_NAME
for name in (GENERATOR_NAME,EXTRACTOR_NAME,CONTRACT_RENDERER_NAME):
    sys.path.insert(0,str(PYTHON_PROJECTS[name]/"src"))
from guavajam.contracts.encoding import canonical,digest
from release_contract.consumer_cli import read_component
from release_contract import package
from release_contract.exposure import discover
from release_contract.scope import check_source
from release_contract.readable import verify_projection
from a_guavajam_native_contract_gfm_renderer.render import write_output


class ConsumerCliContractsTests(unittest.TestCase):
    def setUp(self):
        def source_metadata(component):
            project=tomllib.loads((PYTHON_PROJECTS[component]/"pyproject.toml").read_text())["project"]
            return SimpleNamespace(version=project["version"],entry_points=EntryPoints(
                EntryPoint(name=name,value=value,group="console_scripts") for name,value in project["scripts"].items()))
        self.enterContext(patch("release_contract.consumer_cli.distribution",side_effect=source_metadata))

    def test_all_optional_native_parser_constructors_have_selected_grammar_inputs(self):
        audit=discover(ROOT)
        for component in (GENERATOR_NAME,EXTRACTOR_NAME,CONTRACT_RENDERER_NAME):
            with self.subTest(component=component):
                observed={tuple(item["identity"]) for item in audit["candidates"]
                          if item["component"]==component and item["mechanism"]=="cli-parser"}
                inputs=read_component(component)
                grammars=[item for item in inputs if item["contract"]["profile"]=="guavajam.argparse.v1"]
                self.assertEqual(len(observed),len(grammars))
                self.assertEqual(component,inputs[0]["component"])
                version=tomllib.loads((PYTHON_PROJECTS[component]/"pyproject.toml").read_text())["project"]["version"]
                self.assertEqual({version},{item["version"] for item in inputs})

    def test_generator_grammars_and_converter_obligation_compile_and_render_without_missing_facts(self):
        inputs=read_component(GENERATOR_NAME)
        scope=check_source(ROOT)
        value=package.prepare(inputs,scope=scope)
        commands={tuple(item["contract"]["command"]) for item in inputs
                  if item["contract"]["profile"]=="guavajam.argparse.v1"}
        self.assertEqual(9,len(commands))
        self.assertIn(("python","-m","a_guavajam_static_website_generator.preview_service"),commands)
        self.assertIn(("python","-m","a_guavajam_static_website_generator.service"),commands)
        behavior=next(item["contract"] for item in inputs if item["contract"]["profile"]=="guavajam.behavior.v1")
        self.assertEqual({"presentation.site-origin","presentation.cli-dispatch"},set(behavior["obligations"]))
        with tempfile.TemporaryDirectory() as directory:
            for item in package.render_inputs(value,scope=scope):
                output=Path(directory)/digest(canonical(item))
                ledger=write_output(item,output)
                observed=verify_projection(item,output)
                self.assertEqual(len(ledger["facts"]),observed["native_facts"])

    def test_converter_inputs_need_their_own_behavior_record_in_the_canonical_package(self):
        scope=check_source(ROOT)
        inputs=read_component(GENERATOR_NAME)
        with self.assertRaisesRegex(ValueError,"owning behavioral obligation"):
            package.prepare([item for item in inputs if item["contract"]["profile"]!="guavajam.behavior.v1"],scope=scope)

    def test_conflicting_semantics_cannot_reuse_one_native_converter_identity(self):
        from copy import deepcopy
        scope=check_source(ROOT)
        inputs=deepcopy(read_component(GENERATOR_NAME))
        changed=False
        for item in inputs:
            if item["contract"]["profile"]!="guavajam.argparse.v1":continue
            for parameter in item["contract"]["parameters"]:
                if parameter["converter"]["kind"]=="adapter":
                    parameter["converter"]["description"]="A conflicting interpretation."
                    changed=True
                    break
            if changed:break
        self.assertTrue(changed)
        with self.assertRaisesRegex(ValueError,"conflicting semantics"):package.prepare(inputs,scope=scope)

    def test_native_converter_obligations_have_exact_executed_test_associations(self):
        from a_guavajam_static_website_generator.contracts.cli import CONVERTERS
        from release_contract.requirements import select
        ORIGIN_BINDINGS=select(ROOT).requirements['components'][GENERATOR_NAME]['families']['origin']['obligations']
        self.assertEqual({item.identifier for item in CONVERTERS.values()},set(ORIGIN_BINDINGS))

    def test_every_selected_generator_behavior_has_reviewed_execution_associations(self):
        from release_contract.requirements import select
        families=select(ROOT).requirements['components'][GENERATOR_NAME]['families']
        ORIGIN_BINDINGS=families['origin']['obligations'];DISPATCH_BINDINGS=families['dispatch']['obligations']
        inputs=read_component(GENERATOR_NAME)
        behavior=next(item["contract"] for item in inputs if item["contract"]["profile"]=="guavajam.behavior.v1")
        self.assertFalse(ORIGIN_BINDINGS.keys() & DISPATCH_BINDINGS.keys())
        self.assertEqual(ORIGIN_BINDINGS.keys()|DISPATCH_BINDINGS.keys(),behavior["obligations"].keys())

    def test_duplicate_misowned_and_untyped_behavior_declarations_cannot_claim_native_ownership(self):
        from a_guavajam_static_website_generator.contracts import cli
        origin=next(iter(cli.CONVERTERS.values()))
        for values in (dict(cli.OBLIGATIONS)|{origin.identifier:origin},
                       {"foreign.identity":cli.DISPATCH},{"presentation.cli-dispatch":"untyped"}):
            with self.subTest(values=list(values)),patch.object(cli,"OBLIGATIONS",values):
                with self.assertRaises(ValueError):read_component(GENERATOR_NAME)

    def test_source_grammar_objects_cannot_claim_installed_artifact_observation(self):
        with tempfile.TemporaryDirectory() as directory,patch.object(sys,"prefix",directory):
            with self.assertRaisesRegex(ValueError,"installed prepared environment"):
                read_component(GENERATOR_NAME,installed=True)

    def test_unqualified_unknown_converter_and_unused_declaration_fail_closed(self):
        from a_guavajam_static_website_generator.contracts import cli
        from release_contract.cli import CliProfileError
        with patch.object(cli,"CONVERTERS",{}):
            with self.assertRaises(CliProfileError):read_component(GENERATOR_NAME)
        with patch.object(cli,"CONVERTERS",dict(cli.CONVERTERS)|{str:next(iter(cli.CONVERTERS.values()))}):
            with self.assertRaises(ValueError):read_component(GENERATOR_NAME)

    def test_native_dispatch_omission_and_alias_overlap_do_not_silently_reduce_accounting(self):
        from a_guavajam_static_website_generator.contracts import cli
        with patch.object(cli,"COMMANDS",dict(cli.COMMANDS)|{"unbound":"missing_factory"}):
            with self.assertRaises(ValueError):read_component(GENERATOR_NAME)
        with patch.object(cli,"COMMANDS",dict(cli.COMMANDS)|{"extra-render":"renderer"}):
            with self.assertRaises(ValueError):read_component(GENERATOR_NAME)


if __name__=="__main__":
    unittest.main()
