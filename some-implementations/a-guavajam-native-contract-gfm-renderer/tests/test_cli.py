"""Original bounded native-record fixtures qualify readable semantics and GFM custody."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from guavajam.supporting_gfm import load_gfm_record, anchor_details
from guavajam.source_ast import walk
from guavajam.supporting_metadata import split_frontmatter
from a_guavajam_native_contract_gfm_renderer.common import canonical, RenderError
from a_guavajam_native_contract_gfm_renderer.render import render_input, write_output, read_input


def fixture():
    return {
        "schema": "guavajam.contract-render-input.v1", "component": "example", "version": "0.1.0",
        "contract": {
            "profile": "guavajam.argparse.v1", "command": ["example"],
            "description": {"kind": "text", "value": "A bounded original CLI fixture."},
            "context": {"kind": "null"}, "usage": {"kind": "null"},
            "settings": {"allow_abbrev": True, "exit_on_error": True, "prefix_chars": "-",
                         "argument_default": {"kind": "null"}, "namespace_defaults": {"kind": "mapping", "items": {}}},
            "parameters": [{
                "identity": "--count", "names": ["--count", "-c"], "destination": "count",
                "required": False, "action": "store", "arity": {"kind": "single"},
                "converter": {"kind": "builtin", "identity": "integer"},
                "default": {"declared": True, "value": {"kind": "integer", "value": 3}},
                "constant": {"declared": False, "value": {"kind": "null"}},
                "choices": {"kind": "restricted", "values": [
                    {"kind": "integer", "value": 1}, {"kind": "integer", "value": 2}, {"kind": "integer", "value": 3}]},
                "metavar": {"declared": False, "value": {"kind": "null"}},
                "help": {"kind": "text", "value": "How many observations to include."},
            }], "groups": [], "subcommand_selection": None, "positional_order": [], "subcommands": [],
        },
    }


class CliRenderingTests(unittest.TestCase):
    def test_every_generated_fact_is_an_actual_native_gfm_anchor_and_spec_has_explicit_type(self):
        value = fixture()
        files, ledger = render_input(value)
        self.assertEqual(1, len(files))
        self.assertEqual(21, len(ledger["facts"]))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name, raw in files.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(raw)
                _, anchors, _, _ = load_gfm_record(path, root=root)
                _, metadata, _ = split_frontmatter(raw.decode())
                self.assertEqual("cli", dict(metadata)["spec-type"])
                self.assertEqual("generated", dict(metadata)["basis"])
                owned = {fact["anchor"] for fact in ledger["facts"] if fact["document"] == name}
                context={target for target in anchors if target.startswith("context-")}
                self.assertEqual(4,len(context))
                self.assertEqual(owned | {"metadata"} | context, set(anchors))

    def test_converter_change_changes_readable_passage_but_preserves_its_citation_location(self):
        first = fixture()
        before, left = render_input(first)
        first["contract"]["parameters"][0]["converter"]["identity"] = "float"
        after, right = render_input(first)
        old = next(f for f in left["facts"] if f["coordinate"][-1] == "converter")
        new = next(f for f in right["facts"] if f["coordinate"][-1] == "converter")
        self.assertEqual((old["document"], old["anchor"]), (new["document"], new["anchor"]))
        self.assertNotEqual(old["native_sha256"], new["native_sha256"])
        self.assertNotEqual(old["passage_sha256"], new["passage_sha256"])
        self.assertIn(b"Convert the input to an integer.", before[old["document"]])
        self.assertIn(b"Convert the input to a floating-point number.", after[new["document"]])

    def test_map_order_and_display_description_do_not_move_semantic_anchors(self):
        value = fixture(); before, first = render_input(value)
        value = {key: value[key] for key in reversed(value)}
        same, second = render_input(value)
        self.assertEqual(before, same); self.assertEqual(first, second)
        value["contract"]["description"]["value"] = "Another visible description."
        changed, third = render_input(value)
        self.assertEqual([(f["coordinate"], f["document"], f["anchor"]) for f in first["facts"]],
                         [(f["coordinate"], f["document"], f["anchor"]) for f in third["facts"]])
        self.assertNotEqual(before, changed)

    def test_unknown_profiles_fields_actions_and_literals_are_rejected(self):
        changes = [
            lambda v: v["contract"].update(profile="unknown"),
            lambda v: v["contract"].update(unowned=True),
            lambda v: v["contract"].pop("positional_order"),
            lambda v: v["contract"].update(positional_order=[{"kind":"parameter","identity":"unknown"}]),
            lambda v: v["contract"].update(positional_order=[{"kind":"subcommand"}]),
            lambda v: v["contract"]["parameters"][0].update(action="custom-action"),
            lambda v: v["contract"]["parameters"][0]["converter"].update(identity="unknown"),
            lambda v: v["contract"]["parameters"][0]["help"].update(kind="mapping", items={}),
            lambda v: v["contract"]["parameters"][0]["default"]["value"].update(kind="object"),
        ]
        for mutate in changes:
            value = fixture(); mutate(value)
            with self.subTest(mutation=changes.index(mutate)), self.assertRaises(RenderError):
                render_input(value)

    def test_aliases_groups_and_explicit_empty_choice_set_are_readable(self):
        value = fixture(); parameter = value["contract"]["parameters"][0]
        parameter["choices"] = {"kind": "restricted", "values": []}
        value["contract"]["groups"] = [{"required": True, "members": ["--count"]}]
        files, ledger = render_input(value)
        text = b"".join(files.values()).decode()
        self.assertIn("Choose exactly one member.", text)
        self.assertIn("The allowed choice set is empty.", text)
        self.assertIn("Spelling.", text)
        self.assertIn("-c", text)

    def test_literal_data_is_inert_and_cannot_create_raw_markup_or_execute(self):
        value = fixture()
        value["contract"]["description"]["value"] = "<script>bad()</script> __import__('os')"
        with patch("subprocess.run", side_effect=AssertionError("no execution")), patch("importlib.import_module", side_effect=AssertionError("no imports")):
            files, _ = render_input(value)
        codes = []
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name, raw in files.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
                ast, _, _, _ = load_gfm_record(path, root=root)
                for block in ast["blocks"]:
                    if anchor_details(block) is None:
                        self.assertFalse(any(node["t"] in {"RawInline", "RawBlock"} for node in walk(block)))
                    codes.extend(node["c"][1] for node in walk(block) if node["t"] == "Code")
        self.assertIn(value["contract"]["description"]["value"], [json.loads(text) for text in codes])

    def test_new_output_is_complete_and_existing_output_and_claim_are_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); output = root / "rendered"
            ledger = write_output(fixture(), output)
            self.assertEqual(set(ledger["files"]) | {"RENDERING.json"},
                             {p.relative_to(output).as_posix() for p in output.rglob("*") if p.is_file()})
            snapshot = {p: p.read_bytes() for p in output.rglob("*") if p.is_file()}
            with self.assertRaises(RenderError): write_output(fixture(), output)
            self.assertEqual(snapshot, {p: p.read_bytes() for p in snapshot})
            claim = root / "other.rendering"; claim.write_text("another renderer owns this")
            with self.assertRaises(FileExistsError): write_output(fixture(), root / "other")
            self.assertEqual("another renderer owns this", claim.read_text())

    def test_duplicate_json_and_unqualified_extra_envelope_fields_fail(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.json"
            source.write_text('{"schema":"one","schema":"two"}')
            with self.assertRaises(RenderError): read_input(source)
        value = fixture(); value["release_authorized"] = True
        with self.assertRaises(RenderError): render_input(value)

    def test_explicit_encoding_profile_and_bounds_do_not_accept_floating_json_or_truncate(self):
        self.assertEqual(b'{"a":1,"b":true}\n', canonical({"b": True, "a": 1}))
        with self.assertRaises(RenderError): canonical({"floating": 0.5})
        with patch("a_guavajam_native_contract_gfm_renderer.render.MAX_INPUT_BYTES", 1):
            with self.assertRaises(RenderError): render_input(fixture())
        with patch("a_guavajam_native_contract_gfm_renderer.common.MAX_RECORD_BYTES", 1):
            with self.assertRaises(RenderError): render_input(fixture())
