"""Every discovered core grammar must have native, runtime and readable ownership."""
from contextlib import redirect_stderr
import importlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import types

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tools"))
from workspace import PROJECTS,CONTRACT_RENDERER_NAME
sys.path.insert(0,str(PROJECTS[CONTRACT_RENDERER_NAME]/"src"))

from guavajam.contracts import cli
from release_contract import installed,package
from release_contract.exposure import discover
from release_contract.scope import check_source
from release_contract.readable import verify_projection
from a_guavajam_native_contract_gfm_renderer.render import write_output
from a_guavajam_native_contract_gfm_renderer.common import canonical,digest


class CoreCliContractsTests(unittest.TestCase):
    def setUp(self):
        self.scope=check_source(ROOT)

    def test_independently_discovered_native_constructors_have_exact_factory_ownership(self):
        audit=discover(ROOT)
        observed={tuple(item["identity"]) for item in audit["candidates"]
                  if item["component"]=="guavajam" and item["mechanism"]=="cli-parser"}
        factories=installed.cli_factories()
        claimed={(factory.__module__,factory.__qualname__) for factory in factories.values()}
        self.assertEqual(observed,claimed)
        self.assertEqual(len(claimed),len(factories))
        self.assertEqual({("guavajam",),("python","-m","guavajam.local_assets")}|
                         {("guavajam",name) for name in cli.COMMANDS},set(factories))

    def test_native_factories_are_the_same_objects_imported_by_actual_runtime_modules(self):
        for command,module in cli.COMMANDS.items():
            actual=importlib.import_module("guavajam."+module)
            with self.subTest(command=command):
                # Most entry points directly import the owner; the audit command
                # wraps it to bind the separately configured GUAVAJAM_BASE_SHA.
                direct=getattr(actual,"declaration_parser",actual.argument_parser)
                self.assertIs(direct,installed.cli_factories()[("guavajam",command)])
        from guavajam.local_assets import argument_parser
        self.assertIs(argument_parser,installed.cli_factories()[("python","-m","guavajam.local_assets")])

    def test_dispatcher_selects_all_native_commands_without_running_implementations(self):
        from guavajam import cli as runtime
        for command,module in cli.COMMANDS.items():
            with self.subTest(command=command):
                target=types.SimpleNamespace(main=lambda:17)
                with patch.object(sys,"argv",["guavajam",command,"--help"]):
                    with patch.object(runtime.importlib,"import_module",return_value=target) as selected:
                        self.assertEqual(17,runtime.main())
                        self.assertEqual(["guavajam "+command,"--help"],sys.argv)
                    selected.assert_called_once_with("."+module,"guavajam")

    def test_missing_and_invalid_dispatch_values_have_argparse_exit_semantics(self):
        from guavajam import cli as runtime
        for argv in ([],["unknown-command"]):
            with self.subTest(argv=argv),patch.object(sys,"argv",["guavajam",*argv]):
                with redirect_stderr(io.StringIO()) as stream:
                    with self.assertRaises(SystemExit) as result:runtime.main()
                self.assertEqual(2,result.exception.code)
                self.assertIn("usage:",stream.getvalue())
                self.assertIn("error:",stream.getvalue())

    def test_all_core_grammars_compile_without_optional_converters_or_hidden_command_selection(self):
        parsers,raw,obligations=installed.inputs()
        value,contracts=installed.compile(parsers,raw,obligations,scope=self.scope)
        self.assertEqual(set(installed.cli_factories()),set(contracts["cli"]))
        actual={tuple(item["command"]) for item in value["components"]["guavajam"]["native"]
                if item["profile"]=="guavajam.argparse.v1"}
        self.assertEqual(set(parsers),actual)
        self.assertEqual(len(parsers)+3,len(value["components"]["guavajam"]["native"]))
        from guavajam.contracts.catalog import STRUCTURE as catalog_structure
        from guavajam.contracts.s3 import STRUCTURE as s3_structure
        self.assertEqual({catalog_structure["$id"],s3_structure["$id"]},set(contracts["json-schema"]))
        self.assertEqual(value,package.decode(canonical(value),scope=self.scope))

    def test_every_core_grammar_renders_disjoint_complete_fact_passages(self):
        parsers,raw,obligations=installed.inputs()
        value,_=installed.compile(parsers,raw,obligations,scope=self.scope)
        documents=set();coordinates=set();commands=set()
        with tempfile.TemporaryDirectory() as directory:
            for item in package.render_inputs(value,scope=self.scope):
                if item["contract"]["profile"]!="guavajam.argparse.v1":continue
                commands.add(tuple(item["contract"]["command"]))
                output=Path(directory)/digest(canonical(item))
                ledger=write_output(item,output)
                verified=verify_projection(item,output)
                self.assertEqual(len(ledger["facts"]),verified["native_facts"])
                files=set(ledger["files"])
                facts={tuple(fact["coordinate"]) for fact in ledger["facts"]}
                self.assertFalse(files & documents)
                self.assertFalse(facts & coordinates)
                documents.update(files);coordinates.update(facts)
        self.assertEqual(set(parsers),commands)

    def test_omitted_native_command_changes_package_identity_and_requires_review(self):
        parsers,raw,obligations=installed.inputs()
        original,_=installed.compile(parsers,raw,obligations,scope=self.scope)
        removed=dict(parsers);del removed[("guavajam","assets-release")]
        candidate,_=installed.compile(removed,raw,obligations,scope=self.scope)
        result=package.compare(original,candidate,scope=self.scope,previous_usage=installed.qualification_usage(),current_usage=installed.qualification_usage())
        self.assertEqual("review-required",result["status"])
        self.assertEqual([{"component":"guavajam","kind":"cli","subject":["guavajam","assets-release"],
                           "comparison":{"status":"review-required","reason":"native subject added or removed"}}],
                         result["changes"])

    def test_dispatcher_and_module_entry_grammars_are_not_silently_replaced_by_one_command(self):
        parsers,raw,obligations=installed.inputs()
        original,_=installed.compile(parsers,raw,obligations,scope=self.scope)
        for command in (("guavajam",),("python","-m","guavajam.local_assets")):
            with self.subTest(command=command):
                selected=dict(parsers);del selected[command]
                changed,_=installed.compile(selected,raw,obligations,scope=self.scope)
                result=package.compare(original,changed,scope=self.scope,previous_usage=installed.qualification_usage(),current_usage=installed.qualification_usage())
                self.assertEqual("review-required",result["status"])
                self.assertEqual(list(command),result["changes"][0]["subject"])


if __name__=="__main__":
    unittest.main()
