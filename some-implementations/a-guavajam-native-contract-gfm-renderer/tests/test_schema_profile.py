"""Original native schema fixtures cover typed positions and exact pinned resources."""
from decimal import Decimal
import json
import unittest
from unittest.mock import patch

from a_guavajam_native_contract_gfm_renderer.common import RenderError
from a_guavajam_native_contract_gfm_renderer.schema_profile import (
    PROFILE, DIALECT, COORDINATE_POLICY, Graph, parse, literal, number)


def record(schema=None, **overrides):
    value = {"profile":PROFILE, "dialect":DIALECT, "root":"urn:example:root:v1",
        "format_policy":"annotation", "coordinate_policy":COORDINATE_POLICY,
        "resources":{"urn:example:root:v1":json.dumps(schema if schema is not None else {"type":"object"})}}
    return value | overrides


class SchemaProfileTests(unittest.TestCase):
    def test_only_schema_positions_are_traversed_and_literal_data_remains_literal(self):
        data = {"title":"literal", "description":"data", "$ref":"https://not-a-reference.example",
                "properties":{"unknown-keyword":True}}
        schema = {"default":data, "const":data, "enum":[data], "examples":[data],
            "properties":{"name":{"type":"string"}},
            "allOf":[True,{"if":{"type":"object"},"then":False,"else":True}]}
        graph = Graph(record(schema))
        pointers = {pointer for _,pointer in graph.nodes}
        self.assertEqual({"", "/properties/name", "/allOf/0", "/allOf/1",
            "/allOf/1/if", "/allOf/1/then", "/allOf/1/else"}, pointers)
        self.assertEqual({}, graph.references)
        self.assertEqual(data, graph.roots["urn:example:root:v1"]["default"])

    def test_pinned_reference_graph_links_cycles_without_expanding_or_fetching_them(self):
        value = record({"$defs":{"node":{"anyOf":[{"type":"null"},{"$ref":"#/$defs/node"}]}},
                        "$ref":"urn:example:other:v1#/properties/value"})
        value["resources"]["urn:example:other:v1"] = json.dumps({
            "properties":{"value":{"$ref":"urn:example:root:v1#/$defs/node"}}})
        with patch("urllib.request.urlopen", side_effect=AssertionError("no network")):
            graph = Graph(value)
        self.assertEqual(("urn:example:root:v1","/$defs/node"),
                         graph.references["urn:example:root:v1","/$defs/node/anyOf/1"])
        self.assertEqual(("urn:example:other:v1","/properties/value"),
                         graph.references["urn:example:root:v1",""])

    def test_references_cannot_target_literal_data_or_non_schema_containers(self):
        for schema in ({"default":{"x":True},"$ref":"#/default/x"},
                       {"properties":{"x":True},"$ref":"#/properties"},
                       {"$defs":{"a/b~c":True},"$ref":"#/$defs/a~2b"},
                       {"$ref":"#missing"},
                       {"$ref":"https://missing.example/schema.json"},
                       {"$ref":"#/%24defs/x"}):
            with self.subTest(schema=schema), self.assertRaises(RenderError):
                Graph(record(schema))
        graph=Graph(record({"$defs":{"a/b~c":False},"$ref":"#/$defs/a~1b~0c"}))
        self.assertEqual(("urn:example:root:v1","/$defs/a~1b~0c"),
                         graph.references["urn:example:root:v1",""])

    def test_unknown_keywords_custom_vocabulary_and_ambiguous_ids_fail_closed(self):
        for schema in ({"custom":1},{"$vocabulary":{}},{"$dynamicRef":"#x"},
                       {"$anchor":"name"},{"$id":"urn:example:other:v1"},
                       {"properties":{"x":{"$id":"urn:example:nested:v1"}}},
                       {"properties":{"x":{"$schema":DIALECT}}},
                       {"$schema":"https://example.org/custom-dialect"},
                       {"properties":{"x":{"$comment":False}}}):
            with self.subTest(schema=schema), self.assertRaises(RenderError):
                Graph(record(schema))
        for policy in ("assertion",None):
            with self.assertRaises(RenderError):
                Graph(record(format_policy=policy))

    def test_standard_keyword_shapes_fail_instead_of_silently_disappearing(self):
        for schema in ({"allOf":[]},{"prefixItems":[]},{"anyOf":{}},{"oneOf":[1]},
                       {"prefixItems":True},{"properties":[]},{"items":1},
                       {"minLength":True},{"maxItems":-1},{"minimum":True},
                       {"multipleOf":0},{"type":[]},{"type":["string","string"]},
                       {"type":"unknown"},{"required":["x","x"]},{"required":"x"},
                       {"dependentRequired":{"x":[1]}},{"enum":True},{"examples":False},{"readOnly":"yes"}):
            with self.subTest(schema=schema), self.assertRaises(RenderError):
                Graph(record(schema))
        Graph(record({"prefixItems":[True], "type":["integer","null"],
                      "dependentRequired":{"x":["y"]},"minLength":0.0}))

    def test_json_numbers_are_exact_and_numeric_equivalence_is_not_binary_float_equality(self):
        values = parse('{"small":0.10000000000000000000000000001,"one":1.0,"large":1e1000}')
        self.assertEqual(Decimal("0.10000000000000000000000000001"), values["small"])
        self.assertEqual(number(1), number(values["one"]))
        self.assertEqual(number(1000), number(Decimal("1e3")))
        self.assertEqual(number(Decimal("-0.0")), number(0))
        self.assertNotEqual(number(Decimal("0.1")), number(values["small"]))
        self.assertEqual(1000, number(values["large"])["exponent"])
        for value in (0.1, Decimal("NaN"), Decimal("Infinity"), Decimal("1e100001")):
            with self.subTest(value=str(value)), self.assertRaises(RenderError):
                number(value)
        self.assertNotEqual(literal(True), literal(1))
        self.assertEqual(2,len(Graph(record({"enum":[1,1.0]})).roots["urn:example:root:v1"]["enum"]))
        Graph(record({"enum":[]}))

    def test_duplicate_members_nonfinite_tokens_and_invalid_resource_custody_fail(self):
        for text in ('{"type":"string","type":"number"}','{"minimum":NaN}','{"minimum":Infinity}'):
            with self.assertRaises(RenderError):
                Graph(record(resources={"urn:example:root:v1":text}))
        for resources in ({}, {"relative.json":"true"}, {"urn:example:root:v1#part":"true"},
                          {"urn:example:root:v1":'"not a schema"'}):
            with self.assertRaises(RenderError):
                Graph(record(resources=resources))
        for boolean in (True,False):
            self.assertEqual(boolean, Graph(record(boolean)).roots["urn:example:root:v1"])

    def test_resource_node_and_depth_limits_fail_without_truncation(self):
        with patch("a_guavajam_native_contract_gfm_renderer.schema_profile.MAX_NODES",1):
            with self.assertRaises(RenderError):
                Graph(record({"items":True}))
        with patch("a_guavajam_native_contract_gfm_renderer.schema_profile.MAX_RESOURCE_BYTES",1):
            with self.assertRaises(RenderError):
                Graph(record({}))
        value = 1
        for _ in range(70):
            value = [value]
        with self.assertRaises(RenderError):
            literal(value)
