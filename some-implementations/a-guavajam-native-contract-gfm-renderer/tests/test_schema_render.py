"""Original inert schema and behavior fixtures qualify the optional renderer itself."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from guavajam.supporting_gfm import load_gfm_record
from a_guavajam_native_contract_gfm_renderer.common import RenderError
from a_guavajam_native_contract_gfm_renderer.render import render_input,write_output
from test_schema_profile import record


def envelope(contract):
    return {"schema":"guavajam.contract-render-input.v1","component":"example","version":"0.1.0","contract":contract}


def behavior():
    return envelope({"profile":"guavajam.behavior.v1","obligations":{
        "example.atomic":{"subject":"candidate output","conditions":["A candidate is written."],
            "outcome":"Either publish the complete candidate or preserve the previous output.",
            "parameters":{"limit":{"kind":"integer","value":3}}}}})


class StructuredRenderingTests(unittest.TestCase):
    def test_schema_defaults_formats_and_relationships_are_ordinary_gfm_with_exact_links(self):
        value=envelope(record({"$defs":{"value":{"type":"string"}},"$ref":"#/$defs/value",
            "default":{"title":"literal data"},"format":"date","allOf":[True]}))
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)/"output";ledger=write_output(value,root)
            targets=set()
            for name in ledger['files']:
                _,anchors,_,_=load_gfm_record(root/name,root=root)
                targets.update((Path(name).name,target) for target in anchors)
            for name in ledger["files"]:
                ast,anchors,_,_=load_gfm_record(root/name,root=root)
                contexts={target for target in anchors if target.startswith("context-")}
                self.assertTrue(contexts)
                self.assertEqual({"metadata"}|contexts|{f["anchor"] for f in ledger["facts"] if f["document"]==name},set(anchors))
                from guavajam.source_ast import walk
                for node in walk(ast):
                    if node.get("t")=="Link":
                        path,_,target=node["c"][2][0].partition("#")
                        self.assertIn((path,target),targets)
            text=b"\n".join((root/name).read_bytes() for name in ledger["files"]).decode()
            self.assertIn("runtime insertion is not implied",text)
            self.assertIn("not an assertion",text)
            self.assertIn('"literal data"',text)

    def test_true_and_false_schemas_are_readable_without_invented_structure(self):
        for schema,expected in ((True,"permits every JSON instance"),(False,"No JSON instance satisfies")):
            files,ledger=render_input(envelope(record(schema)))
            self.assertIn(expected,b"\n".join(files.values()).decode())
            self.assertEqual(5,len(ledger["facts"]))

    def test_behavior_parameters_and_promise_changes_keep_their_semantic_locations(self):
        value=behavior();before,left=render_input(value)
        value["contract"]["obligations"]["example.atomic"]["parameters"]["limit"]["value"]=4
        after,right=render_input(value)
        self.assertEqual(4,len(left["facts"]))
        self.assertEqual([(f["document"],f["anchor"]) for f in left["facts"]],
                         [(f["document"],f["anchor"]) for f in right["facts"]])
        self.assertNotEqual(before,after)
        self.assertIn("Either publish the complete candidate",b"\n".join(after.values()).decode())

    def test_unknown_behavior_fields_and_unsupported_literal_values_are_rejected(self):
        for mutate in (
            lambda v:v["contract"]["obligations"]["example.atomic"].update(tests=["not a promise"]),
            lambda v:v["contract"]["obligations"]["example.atomic"].update(conditions=[]),
            lambda v:v["contract"]["obligations"]["example.atomic"]["parameters"].update(limit={"kind":"unknown"}),
            lambda v:v["contract"]["obligations"].update({"unscoped":v["contract"]["obligations"]["example.atomic"]})):
            value=behavior();mutate(value)
            with self.assertRaises(RenderError):render_input(value)

    def test_supplied_literals_cannot_execute_import_fetch_or_create_markup(self):
        value=envelope(record({"default":{"title":"<script>__import__('os')</script>",
                                          "$ref":"https://never-fetch.example/schema"}}))
        with patch("subprocess.run",side_effect=AssertionError("no supplied execution")), \
             patch("urllib.request.urlopen",side_effect=AssertionError("no supplied retrieval")), \
             patch("importlib.import_module",side_effect=AssertionError("no supplied import")):
            files,_=render_input(value)
        self.assertIn("__import__",b"\n".join(files.values()).decode())
        with patch("a_guavajam_native_contract_gfm_renderer.render.MAX_LEDGER_BYTES",1):
            with self.assertRaises(RenderError):render_input(value)
