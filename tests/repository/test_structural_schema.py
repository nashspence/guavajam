"""Independent Draft 2020-12 oracle qualifies the finite owned runtime profile."""
import copy
from pathlib import Path
import sys
import unittest

from jsonschema import Draft202012Validator

from guavajam.contracts.catalog import STRUCTURE, FORMAT_POLICY
from guavajam.structural_schema import StructuralValidator, StructureError, SchemaProfileError


def fixture():
    return {"schema":"guavajam.catalog.v1","hash_algorithm":"sha1","tip":"a"*40,
            "editions":[{"revision":"a"*40,"tree":"b"*40,"published":"2026-12-05","message":"Observed."}]}


class StructuralSchemaConformanceTests(unittest.TestCase):
    def agrees(self,schema,values):
        Draft202012Validator.check_schema(schema)
        oracle=Draft202012Validator(schema)
        native=StructuralValidator(schema,format_policy="annotation")
        for value in values:
            with self.subTest(schema=schema.get("type") if isinstance(schema,dict) else schema,value=value):
                try:native.validate(value);actual=True
                except StructureError:actual=False
                self.assertEqual(oracle.is_valid(value),actual)

    def test_owned_catalog_schema_is_genuine_and_matches_independent_structural_validation(self):
        values=[fixture(),{},None,True,[],fixture()|{"extra":1}]
        for key,replacements in {"schema":[None,1,"other"],"hash_algorithm":[False,"sha256"],
                                 "tip":["A"*40,"a"*39,"a"*41,"a"*40+"\n"]}.items():
            values.extend(fixture()|{key:value} for value in replacements)
        for key,replacements in {"revision":["x"*40,None],"tree":[1,"b"*41],
                                 "published":[None,False,"2026-02-30"],"message":[False,1,"é"]}.items():
            for value in replacements:
                item=fixture();item["editions"][0][key]=value;values.append(item)
        values.extend([fixture()|{"editions":[]},fixture()|{"editions":[{}]},
                       fixture()|{"editions":[fixture()["editions"][0]]*10001}])
        self.agrees(STRUCTURE,values)

    def test_native_primitives_boolean_schemas_references_and_siblings_match_the_standard(self):
        cases=[
            (True,[None,False,1,"text",{},[]]),(False,[None,False,1,"text",{},[]]),
            ({"type":"integer"},[True,False,1,1.0,1.5,"1",None]),
            ({"const":1},[True,1,1.0,2,None]),
            ({"type":"string","minLength":1,"maxLength":2},["","x","é","💡","abc",1]),
            ({"type":"array","minItems":1,"maxItems":2,"items":{"type":"boolean"}},[[],[True],[True,False],[True,False,True],[1]]),
            ({"type":"object","required":["x"],"properties":{"x":{"type":"string"}},"additionalProperties":False},
             [{},{"x":"ok"},{"x":1},{"x":"ok","other":1}]),
            ({"type":"object","additionalProperties":{"type":"integer"}},[{},{"x":1},{"x":True}]),
            ({"$defs":{"text":{"type":"string"}},"$ref":"#/$defs/text","minLength":2},["","x","ok",1]),
            ({"type":"string","pattern":"^[a-z]{2}$"},["ab","AB","abc","ab\n",None]),
        ]
        for schema,values in cases:self.agrees(schema,values)

    def test_explicit_s3_schema_is_genuine_and_matches_the_independent_oracle(self):
        from guavajam.contracts.s3 import STRUCTURE as s3_schema
        value={"S3_ENDPOINT":"https://objects.example.test","S3_REGION":"region","S3_BUCKET":"bucket",
               "S3_ACCESS_KEY_ID":"synthetic-id","S3_SECRET_ACCESS_KEY":"synthetic-secret"}
        variants=[value,{},None,[],value|{"UNRELATED":{"literal":True}}]
        variants.extend(value|{name:item} for name in s3_schema["properties"]
                        for item in (None,False,1,{},[], ""))
        for name in ("S3_VERSIONING","S3_OBJECT_LOCK","S3_CONDITIONAL_WRITES"):
            variants.extend(value|{name:item} for item in ("on","off","ON","true"))
        self.agrees(s3_schema,variants)

    def test_unknown_nonlocal_ambiguous_or_unsupported_schema_constructs_fail_closed(self):
        cases=[
            {"unknown":True},{"$vocabulary":{"urn:example:custom":True}},
            {"$dynamicRef":"#node"},{"$anchor":"node"},{"type":["string","null"]},
            {"properties":{"nested":{"$id":"urn:example:nested"}}},
            {"$ref":"https://example.org/schema.json"},{"$ref":"#/$defs/missing"},
            {"$defs":{"loop":{"$ref":"#/$defs/loop"}},"$ref":"#/$defs/loop"},
            {"pattern":"(?P<python_only>x)"},{"maxItems":True},{"required":["x","x"]},
            {"$defs":{"x":True},"$ref":"#/%24defs/x"},{"const":{"literal":"outside runtime profile"}},
        ]
        for schema in cases:
            with self.subTest(schema=schema),self.assertRaises(SchemaProfileError):StructuralValidator(schema)

    def test_format_remains_an_annotation_and_never_inserts_defaults(self):
        schema={"type":"object","properties":{"date":{"type":"string","format":"date","default":"not-a-date","writeOnly":True}}}
        value={}
        StructuralValidator(schema).validate(value)
        self.assertEqual({},value)
        self.agrees(schema,[{},{"date":"not-a-date"}])
        self.agrees({"enum":[None,False,True,1,"1"]},[None,False,True,0,1,1.0,"1",2,[],{}])
        for schema in ({"enum":"text"},{"enum":[{}]},{"enum":[1.5]},{"enum":[None]*129},
                       {"default":{}},{"default":1.5},{"writeOnly":"yes"}):
            with self.subTest(schema=schema),self.assertRaises(SchemaProfileError):StructuralValidator(schema)
