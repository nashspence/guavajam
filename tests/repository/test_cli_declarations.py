"""Native grammar owners preserve runtime behavior and declared keyword presence."""
import argparse
import ast
import importlib
import inspect
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from workspace import PYTHON_PROJECTS, MODULES
from guavajam.contracts.argparse import ArgumentParser
from guavajam import check_publications


class CliDeclarationTests(unittest.TestCase):
    def declarations(self):
        for component, root in PYTHON_PROJECTS.items():
            sys.path.insert(0, str(root / "src"))
            self.addCleanup(sys.path.remove, str(root / "src"))
            module = importlib.import_module(MODULES[component] + ".contracts.cli")
            for name, function in inspect.getmembers(module, inspect.isfunction):
                if function.__module__ == module.__name__:
                    yield component, name, function

    def test_all_native_declarations_construct_without_execution_or_environment_reads(self):
        declarations = tuple(self.declarations())
        def environment(key):
            # Argparse/gettext may inspect locale and terminal presentation;
            # product configuration must be supplied at the owning call site.
            if key in {"LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG", "COLUMNS", "LINES"}:
                raise KeyError(key)
            raise AssertionError("grammar read runtime configuration")
        with patch("subprocess.run", side_effect=AssertionError("no execution")), patch.object(os._Environ, "__getitem__", side_effect=environment):
            for component, name, function in declarations:
                with self.subTest(component=component, command=name):
                    parser = function(prog="example")
                    self.assertIsInstance(parser, ArgumentParser)
                    self.assertIn("usage:", parser.format_help())
                    for action in parser._actions:
                        self.assertIsInstance(action._guavajam_declared_fields, frozenset)

    def test_grammar_construction_is_owned_outside_runtime_implementations(self):
        found = set()
        for component, project in PYTHON_PROJECTS.items():
            for path in (project / "src").rglob("*.py"):
                module = project / "src" / MODULES[component]
                owners = {module / "contracts/cli.py"}
                if component == "guavajam":
                    owners.add(module / "contracts/argparse.py")
                if path in owners:
                    continue
                tree = ast.parse(path.read_text())
                for node in ast.walk(tree):
                    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                        self.assertNotIn(node.func.attr, {"ArgumentParser", "add_argument", "add_subparsers", "add_mutually_exclusive_group"}, str(path))
                    if isinstance(node, ast.ImportFrom) and node.module and node.module.endswith("contracts.cli"):
                        found.add(component)
        self.assertEqual(set(PYTHON_PROJECTS), found)

    def test_runtime_environment_default_is_bound_at_the_explicit_call_site(self):
        from guavajam.contracts.cli import check_publications as declared
        with patch.dict(os.environ, {"GUAVAJAM_BASE_SHA": "a" * 40}):
            self.assertEqual("", declared().parse_args([]).base)
            self.assertEqual("a" * 40, check_publications.argument_parser().parse_args([]).base)

    def test_absent_null_suppressed_default_and_empty_choices_remain_distinct(self):
        parser = ArgumentParser()
        implicit = parser.add_argument("--implicit")
        explicit = parser.add_argument("--explicit", type=None, default=None, choices=None)
        suppressed = parser.add_argument("--suppressed", default=argparse.SUPPRESS)
        empty = parser.add_argument("--empty", choices=[])
        self.assertEqual(implicit.type, explicit.type)
        self.assertNotIn("type", implicit._guavajam_declared_fields)
        self.assertIn("type", explicit._guavajam_declared_fields)
        self.assertNotIn("default", implicit._guavajam_declared_fields)
        self.assertIn("default", explicit._guavajam_declared_fields)
        self.assertEqual(argparse.SUPPRESS, suppressed.default)
        self.assertEqual([], empty.choices)
        self.assertIsNone(explicit.choices)

    def test_group_and_nested_parser_actions_retain_the_same_native_distinctions(self):
        parser = ArgumentParser()
        group = parser.add_mutually_exclusive_group(required=True)
        absent = group.add_argument("--implicit", action="store_true")
        explicit = group.add_argument("--explicit", type=None)
        self.assertNotIn("type", absent._guavajam_declared_fields)
        self.assertIn("type", explicit._guavajam_declared_fields)
        commands = parser.add_subparsers(dest="command")
        child = commands.add_parser("child", aliases=["alias"])
        option = child.add_argument("--count", type=int, default=1)
        self.assertIs(commands.choices["child"], commands.choices["alias"])
        self.assertIsInstance(child, ArgumentParser)
        self.assertEqual(frozenset({"type", "default"}), option._guavajam_declared_fields)
        self.assertEqual(3, child.parse_args(["--count", "3"]).count)
