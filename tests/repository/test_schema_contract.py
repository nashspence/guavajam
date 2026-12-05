"""Independent schema facts, exact literals and scoped directional comparisons."""
import copy
from decimal import Decimal
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from workspace import PROJECTS, CONTRACT_RENDERER_NAME
sys.path.insert(0, str(PROJECTS[CONTRACT_RENDERER_NAME] / "src"))

from jsonschema import Draft202012Validator
from guavajam.contracts.catalog import STRUCTURE
from release_contract.schema import read_resources, reader_facts, normative, digests, compare
from a_guavajam_native_contract_gfm_renderer.schema_profile import Graph, literal


def native(schema):
    return read_resources({"urn:example:root:v1":json.dumps(schema)}, "urn:example:root:v1")


class SchemaContractTests(unittest.TestCase):
    def test_real_catalog_has_native_coverage_for_every_typed_node_and_non_audit_keyword(self):
        identity=STRUCTURE["$id"]
        record=read_resources({identity:json.dumps(STRUCTURE)}, identity)
        graph=Graph(record)
        facts=dict(reader_facts(record))
        self.assertEqual(len(facts),4+sum(1+(len(n) if type(n) is dict else 0) for n in graph.nodes.values()))
        self.assertIn(("json-schema",identity,"/$defs/git-identity","pattern"),facts)
        self.assertIn(("json-schema",identity,"/properties/editions","maxItems"),facts)

    def test_schema_annotations_and_audit_comments_are_distinct_from_literal_application_data(self):
        data={"title":"literal title","description":"literal description","$comment":"literal comment"}
        base=native({"title":"Display title","description":"Display prose","$comment":"Audit only",
                     "default":data,"const":data,"enum":[data],"examples":[data],
                     "properties":{"title":{"title":"Child display", "type":"string"}}})
        changed=copy.deepcopy(base)
        schema=json.loads(changed["resources"][changed["root"]])
        schema.update(title="Other title",description="Other prose")
        schema["$comment"]="Changed audit"
        schema["properties"]["title"]["title"]="Changed child display"
        changed["resources"][changed["root"]]=json.dumps(schema)
        self.assertEqual(digests(base)["normative"],digests(changed)["normative"])
        self.assertNotEqual(digests(base)["native_payload"],digests(changed)["native_payload"])
        self.assertNotEqual(digests(base)["audit"],digests(changed)["audit"])
        self.assertNotIn(("json-schema",base["root"],"","$comment"),dict(reader_facts(base)))
        for key in ("default","const","enum","examples"):
            variant=copy.deepcopy(schema)
            target=variant[key][0] if key in {"enum","examples"} else variant[key]
            target["title"]="Changed literal value"
            value=native(variant)
            self.assertNotEqual(digests(base)["normative"],digests(value)["normative"],key)

    def test_composition_condition_relationships_boolean_nodes_and_references_are_facts(self):
        schema={"allOf":[True,{"if":{"type":"object"},"then":{"required":["value"]},"else":False}],
                "$defs":{"value":{"type":"string"}},"$ref":"#/$defs/value"}
        Draft202012Validator.check_schema(schema)
        value=native(schema)
        facts=dict(reader_facts(value))
        uri=value["root"]
        self.assertEqual({"kind":"ordered-schemas","count":2},facts["json-schema",uri,"","allOf"])
        self.assertEqual({"kind":"subschema"},facts["json-schema",uri,"/allOf/1","if"])
        self.assertEqual({"kind":"boolean","value":False},facts["json-schema",uri,"/allOf/1/else","schema"])
        self.assertEqual([uri,"/$defs/value"],facts["json-schema",uri,"","$ref"]["target"])
        self.assertEqual("json-pointer-with-positional-anonymous-arrays",value["coordinate_policy"])

    def test_original_supported_keyword_shapes_agree_with_the_independent_metaschema(self):
        schemas=[
            True, False, {"enum":[]}, {"enum":[1,1.0,True]}, {"prefixItems":[True,False]},
            {"type":["string","null"],"default":{"title":"literal"}},
            {"allOf":[True],"anyOf":[False,True],"oneOf":[True],"not":False},
            {"if":True,"then":False,"else":True,"dependentSchemas":{"x":{"required":["y"]}}},
            {"items":True,"contains":{"type":"integer"},"minContains":1,"maxContains":2},
            {"properties":{"x":True},"patternProperties":{"^x-":{"type":"string"}},
             "additionalProperties":False,"propertyNames":{"minLength":1},
             "dependentRequired":{"x":["y"]},"minProperties":1,"maxProperties":5},
            {"unevaluatedItems":False,"unevaluatedProperties":True},
            {"contentEncoding":"base64","contentMediaType":"application/json","contentSchema":{"type":"object"}},
            {"minimum":0,"maximum":10,"exclusiveMinimum":-1,"exclusiveMaximum":11,"multipleOf":2},
            {"minLength":0,"maxLength":5,"pattern":"^[a-z]+$","format":"date"},
            {"deprecated":False,"readOnly":True,"writeOnly":False,"examples":[{"description":"literal"}]},
        ]
        for schema in schemas:
            with self.subTest(schema=schema):
                Draft202012Validator.check_schema(schema)
                Graph(native(schema))

    def test_exact_decimal_normalization_preserves_json_numeric_semantics(self):
        root="urn:example:root:v1"
        a=read_resources({root:'{"minimum":1,"default":{"title":1.0}}'},root)
        b=read_resources({root:'{"default":{"title":1e0},"minimum":1.0000}'},root)
        self.assertEqual(digests(a)["normative"],digests(b)["normative"])
        c=read_resources({root:'{"minimum":1.000000000000000000000000001,"default":{"title":1}}'},root)
        self.assertNotEqual(digests(a)["normative"],digests(c)["normative"])
        self.assertEqual(literal(1),literal(Decimal("1.0")))

    def test_known_root_bound_changes_have_explicit_opposite_input_and_output_direction(self):
        before=native({"type":"array","maxItems":10})
        after=native({"type":"array","maxItems":20})
        self.assertEqual("compatible",compare(before,after,direction="accepted-input")["status"])
        self.assertEqual("breaking",compare(before,after,direction="emitted-output")["status"])
        self.assertEqual("breaking",compare(after,before,direction="accepted-input")["status"])
        self.assertEqual("compatible",compare(after,before,direction="emitted-output")["status"])
        with self.assertRaises(ValueError):
            compare(before,after,direction="unspecified")

    def test_unknown_changes_and_nested_bounds_require_review_instead_of_inventing_compatibility(self):
        for before,after in [
            ({"type":"string"},{"type":"number"}),
            ({"type":"array"},{"type":"array","maxItems":5}),
            ({"items":{"maxLength":5}},{"items":{"maxLength":10}}),
            ({"default":{"title":"first"}},{"default":{"title":"second"}}),
            ({"if":True,"then":False},{"if":False,"then":True}),
            ({"maxItems":10},False)]:
            with self.subTest(before=before,after=after):
                result=compare(native(before),native(after),direction="accepted-input")
                self.assertEqual("review-required",result["status"])
                self.assertTrue(result["changes"])

    def test_whitespace_and_mapping_order_change_payload_but_not_normative_equality(self):
        root="urn:example:root:v1"
        a=read_resources({root:'{"type":"object","properties":{"x":true,"y":false}}'},root)
        b=read_resources({root:'{ "properties": {"y":false,"x":true}, "type":"object" }'},root)
        self.assertEqual("unchanged",compare(a,b,direction="accepted-input")["status"])
        self.assertNotEqual(digests(a)["native_payload"],digests(b)["native_payload"])
        self.assertEqual(normative(a),normative(b))
