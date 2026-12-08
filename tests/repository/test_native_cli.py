"""Typed CLI readouts retain meaningful distinctions and reject unqualified constructs."""
import argparse
import copy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from guavajam.contracts.argparse import ArgumentParser
from guavajam.contracts.cli import asset_versions
from release_contract.cli import CliProfileError, ConverterAdapter, literal, read_parser, reader_facts


class NativeCliTests(unittest.TestCase):
    def test_real_integer_to_float_change_is_a_different_independently_enumerated_fact(self):
        parser = asset_versions(prog="guavajam asset-pin")
        before = read_parser(parser, ["guavajam", "asset-pin"])
        next(a for a in parser._actions if "--retain-until" in a.option_strings).type = float
        after = read_parser(parser, ["guavajam", "asset-pin"])
        left, right = dict(reader_facts(before)), dict(reader_facts(after))
        changed = {key for key in left if left[key] != right[key]}
        self.assertEqual({("guavajam", "asset-pin", "parameter", "--retain-until", "converter")}, changed)

    def test_declared_presence_null_suppression_and_empty_choices_are_distinct(self):
        parser = ArgumentParser()
        parser.add_argument("--implicit")
        parser.add_argument("--explicit", type=None, default=None, choices=None)
        parser.add_argument("--suppressed", default=argparse.SUPPRESS)
        parser.add_argument("--empty", choices=[])
        values = {p["identity"]: p for p in read_parser(parser, ["example"])["parameters"]}
        self.assertEqual({"kind": "implicit"}, values["--implicit"]["converter"])
        self.assertEqual({"kind": "none"}, values["--explicit"]["converter"])
        self.assertFalse(values["--implicit"]["default"]["declared"])
        self.assertTrue(values["--explicit"]["default"]["declared"])
        self.assertEqual({"kind": "suppressed"}, values["--suppressed"]["default"]["value"])
        self.assertEqual({"kind": "restricted", "values": []}, values["--empty"]["choices"])

    def test_aliases_arity_groups_and_actions_are_explicit(self):
        parser = ArgumentParser()
        group = parser.add_mutually_exclusive_group(required=True)
        group.add_argument("--alpha", "-a", nargs=2, type=int)
        group.add_argument("--beta", action="append")
        children = parser.add_subparsers(dest="command", required=True)
        children.add_parser("child", aliases=["other"])
        record = read_parser(parser, ["example"])
        values = {p["identity"]: p for p in record["parameters"]}
        self.assertEqual(["--alpha", "-a"], values["--alpha"]["names"])
        self.assertEqual({"kind": "fixed", "count": 2}, values["--alpha"]["arity"])
        self.assertEqual("append", values["--beta"]["action"])
        self.assertEqual([{"members": ["--alpha", "--beta"], "required": True}], record["groups"])
        self.assertEqual(["other"], record["subcommands"][0]["aliases"])
        self.assertTrue(record["subcommand_selection"]["required"])

    def test_unknown_converters_actions_and_parser_settings_fail_closed(self):
        parser = ArgumentParser()
        action = parser.add_argument("--value", type=lambda x: x)
        with self.assertRaisesRegex(CliProfileError, "converter"):
            read_parser(parser, ["example"])
        adapter = ConverterAdapter("example.identity.v1", "Accept the input text unchanged.", "example.identity")
        record = read_parser(parser, ["example"], adapters={action.type: adapter})
        self.assertEqual("adapter", next(p for p in record["parameters"] if p["identity"] == "--value")["converter"]["kind"])
        class Custom(argparse.Action):
            def __call__(self, parser, namespace, values, option_string=None):
                pass
        parser = ArgumentParser()
        parser.add_argument("--custom", action=Custom)
        with self.assertRaisesRegex(CliProfileError, "action"):
            read_parser(parser, ["example"])
        with self.assertRaisesRegex(CliProfileError, "settings"):
            read_parser(ArgumentParser(fromfile_prefix_chars="@"), ["example"])

    def test_ordinary_unowned_argparse_or_unknown_literal_is_not_qualified(self):
        with self.assertRaisesRegex(CliProfileError, "native declaration"):
            read_parser(argparse.ArgumentParser(), ["example"])
        for value in (object(), float("inf"), {1: "not a text key"}, {"set"}):
            with self.subTest(value_type=type(value).__name__), self.assertRaises(CliProfileError):
                literal(value)

    def test_native_identities_do_not_depend_on_title_or_option_declaration_order(self):
        first = ArgumentParser(description="First display title")
        first.add_argument("--alpha"); first.add_argument("--beta")
        second = ArgumentParser(description="Second display title")
        second.add_argument("--beta"); second.add_argument("--alpha")
        left = dict(reader_facts(read_parser(first, ["example"])))
        right = dict(reader_facts(read_parser(second, ["example"])))
        self.assertEqual(set(left), set(right))
        self.assertEqual({("example", "command", "description")}, {key for key in left if left[key] != right[key]})

    def test_extra_namespace_defaults_and_usage_are_facts_and_readouts_are_detached(self):
        parser = ArgumentParser(usage="example [arguments]")
        action = parser.add_argument("--alpha")
        parser.set_defaults(extra="declared namespace member")
        before = read_parser(parser, ["example"])
        action.option_strings.append("--new-alias")
        after = read_parser(parser, ["example"])
        self.assertNotIn("--new-alias", next(p for p in before["parameters"] if p["identity"] == "--alpha")["names"])
        facts = dict(reader_facts(before))
        self.assertEqual({"kind": "text", "value": "example [arguments]"}, facts[("example", "command", "usage")])
        self.assertEqual("declared namespace member",
                         facts[("example", "setting", "namespace_defaults")]["items"]["extra"]["value"])
        self.assertNotEqual(before, after)

    def test_positional_order_is_a_native_fact_and_reversing_it_changes_actual_parsing(self):
        def parser(names):
            result = ArgumentParser()
            for name in names:
                result.add_argument(name)
            return result
        left = parser(["source","destination"]); right = parser(["destination","source"])
        first = read_parser(left,["example"]); second = read_parser(right,["example"])
        self.assertEqual(first["parameters"],second["parameters"])
        self.assertEqual({"source":"alpha","destination":"beta"},vars(left.parse_args(["alpha","beta"])))
        self.assertEqual({"destination":"alpha","source":"beta"},vars(right.parse_args(["alpha","beta"])))
        before, after = dict(reader_facts(first)),dict(reader_facts(second))
        self.assertEqual({("example","command","positional_order")},
                         {key for key in before if before[key] != after[key]})
        from release_contract.cli import compare
        self.assertEqual("review-required",compare(first,second)["status"])

    def test_positional_order_owns_the_subcommand_slot_without_relying_on_parameter_sorting(self):
        parser = ArgumentParser()
        parser.add_argument("workspace")
        commands = parser.add_subparsers(dest="command",required=True)
        commands.add_parser("inspect").add_argument("document")
        value = read_parser(parser,["example"])
        self.assertEqual([{"kind":"parameter","identity":"workspace"},{"kind":"subcommand"}],value["positional_order"])
        self.assertEqual([{"kind":"parameter","identity":"document"}],
                         value["subcommands"][0]["parser"]["positional_order"])
        self.assertEqual({"workspace":"local","command":"inspect","document":"manuscript"},
                         vars(parser.parse_args(["local","inspect","manuscript"])))
        for order in ([],[{"kind":"parameter","identity":"workspace"}],
                      [{"kind":"subcommand"},{"kind":"subcommand"}],
                      [{"kind":"parameter","identity":"unknown"},{"kind":"subcommand"}]):
            changed = copy.deepcopy(value); changed["positional_order"] = order
            with self.subTest(order=order),self.assertRaises(CliProfileError):
                list(reader_facts(changed))

    def test_unsupported_readout_fields_cannot_be_silently_skipped(self):
        value = read_parser(ArgumentParser(), ["example"])
        value["unowned"] = True
        with self.assertRaisesRegex(CliProfileError, "unsupported native"):
            list(reader_facts(value))
