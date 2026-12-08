"""Independent native-to-GFM qualification rejects omissions and misleading passages."""
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tools"))
from workspace import PROJECTS,CONTRACT_RENDERER_NAME
sys.path.insert(0,str(PROJECTS[CONTRACT_RENDERER_NAME]/"src"))

from guavajam.contracts.catalog import OBLIGATIONS, STRUCTURE
from release_contract.schema import read_resources, reader_facts as schema_facts
from release_contract.behavior import read_obligations, reader_facts as behavior_facts
from release_contract.readable import verify_projection, ProjectionError
from a_guavajam_native_contract_gfm_renderer.render import write_output
from a_guavajam_native_contract_gfm_renderer.common import canonical,digest,RenderError


def envelope(contract):
    return {"schema":"guavajam.contract-render-input.v1","component":"guavajam","version":"0.1.0","contract":contract}


def schema_input(schema):
    uri="urn:example:projection:v1"
    return envelope(read_resources({uri:json.dumps(schema)},uri))


class SchemaBehaviorProjectionTests(unittest.TestCase):
    def setUp(self):
        self.root=Path(self.enterContext(tempfile.TemporaryDirectory()))

    def output(self,value,name="output"):
        output=self.root/name
        ledger=write_output(value,output)
        return output,ledger

    def rehash(self,output,ledger):
        for name in ledger["files"]:
            raw=(output/name).read_bytes()
            ledger["files"][name]=digest(raw)
            for fact in ledger["facts"]:
                if fact["document"]==name:
                    match=re.search('<a name="'+fact["anchor"]+'"></a>\n\n([^\n]+)\n',raw.decode())
                    if match:
                        fact["passage_sha256"]=digest((match[1]+"\n").encode())
        (output/"RENDERING.json").write_bytes(canonical(ledger))

    def test_real_catalog_structure_and_every_behavioral_promise_have_actual_citable_passages(self):
        uri=STRUCTURE["$id"]
        schema=envelope(read_resources({uri:(ROOT/"src/guavajam/contracts/schemas/catalog.schema.json").read_text()},uri))
        behavior=envelope(read_obligations(OBLIGATIONS))
        for kind,value,reader in (("json-schema",schema,schema_facts),("behavior",behavior,behavior_facts)):
            with self.subTest(kind=kind):
                output,ledger=self.output(value,kind)
                result=verify_projection(value,output)
                self.assertEqual(len(dict(reader(value["contract"]))),result["native_facts"])
                self.assertEqual(kind+"-readable-projection",result["qualification_scope"])
                self.assertTrue(all("/spec-"+kind+"-" in name for name in ledger["files"]))
                self.assertTrue(all(b"spec-type: "+kind.encode() in (output/name).read_bytes() for name in ledger["files"]))

    def test_separate_schema_roots_have_disjoint_real_citation_targets_in_one_component(self):
        inventories,coordinates = set(),set()
        for index,uri in enumerate(("urn:example:first:v1","urn:example:second:v1")):
            value = envelope(read_resources({uri:'{"type":"string"}'},uri))
            output,ledger = self.output(value,"schema-" + str(index))
            verify_projection(value,output)
            files = set(ledger["files"])
            facts = {tuple(fact["coordinate"]) for fact in ledger["facts"]}
            self.assertFalse(inventories & files)
            self.assertFalse(coordinates & facts)
            inventories.update(files); coordinates.update(facts)

    def test_composition_conditions_recursive_references_and_literal_json_data_are_readable(self):
        value=schema_input({"$defs":{"node":{"anyOf":[{"type":"null"},{"$ref":"#/$defs/node"}]}},
            "$ref":"#/$defs/node","allOf":[True],"if":{"type":"object"},"then":{"required":["x"]},"else":False,
            "default":{"title":"literal title","properties":{"$ref":"not a schema"}},"enum":[False,{"description":"literal"}],
            "examples":[{"title":"example"}],"format":"date"})
        output,ledger=self.output(value)
        verify_projection(value,output)
        text=b"\n".join((output/name).read_bytes() for name in ledger["files"]).decode()
        self.assertIn("runtime insertion is not implied",text)
        self.assertIn("sibling keywords still apply",text)
        self.assertIn("Every listed subschema must match",text)
        self.assertIn("Anonymous array positions are positional",text)
        self.assertIn('"literal title"',text)
        self.assertIn('"not a schema"',text)
        self.assertNotIn("Audit only",text)

    def test_every_supported_schema_keyword_has_a_readable_gfm_passage_and_native_value_coverage(self):
        schema={
            "title":"Display title","description":"Display prose","type":["object","null"],
            "properties":{"x":True},"patternProperties":{"^x-":False},"additionalProperties":False,
            "propertyNames":{"type":"string"},"required":["x"],"dependentRequired":{"x":["y"]},
            "dependentSchemas":{"x":True},"minProperties":0,"maxProperties":5,
            "prefixItems":[True],"items":False,"contains":True,"minContains":0,"maxContains":2,
            "minItems":0,"maxItems":10,"uniqueItems":True,"unevaluatedItems":False,"unevaluatedProperties":True,
            "minimum":0,"maximum":10,"exclusiveMinimum":-1,"exclusiveMaximum":11,"multipleOf":2,
            "minLength":0,"maxLength":10,"pattern":"^[a-z]+$","format":"date",
            "contentEncoding":"base64","contentMediaType":"application/json","contentSchema":{"type":"object"},
            "deprecated":True,"readOnly":True,"writeOnly":False,"default":None,"const":{"title":"literal"},
            "enum":[],"examples":[["literal",1,True,None]],"allOf":[True],"anyOf":[True],
            "oneOf":[True],"not":False,"if":True,"then":True,"else":False,"$comment":"Audit only",
        }
        value=schema_input(schema);output,ledger=self.output(value)
        verify_projection(value,output)
        self.assertFalse(any(f["coordinate"][-1]=="$comment" for f in ledger["facts"]))

    def test_native_numeric_and_literal_changes_change_readable_passages_without_moving_coordinates(self):
        first=schema_input({"maxItems":10,"default":{"title":"first","n":1}})
        output,before=self.output(first,"first");verify_projection(first,output)
        second=schema_input({"maxItems":20,"default":{"title":"second","n":2}})
        output,after=self.output(second,"second");verify_projection(second,output)
        left={tuple(f["coordinate"]):f for f in before["facts"]}
        right={tuple(f["coordinate"]):f for f in after["facts"]}
        self.assertEqual(left.keys(),right.keys())
        for key in left:
            self.assertEqual((left[key]["document"],left[key]["anchor"]),(right[key]["document"],right[key]["anchor"]))
            if left[key]["native_sha256"]!=right[key]["native_sha256"]:
                self.assertNotEqual(left[key]["passage_sha256"],right[key]["passage_sha256"])

    def test_omitted_native_schema_fact_and_wrong_native_payload_fail(self):
        value=schema_input({"maxItems":10})
        for kind in ("omit","payload"):
            output,ledger=self.output(value,kind)
            if kind=="omit":
                ledger["facts"].pop()
            else:
                ledger["facts"][0]["native_sha256"]="0"*64
            (output/"RENDERING.json").write_bytes(canonical(ledger))
            with self.assertRaises(ProjectionError):
                verify_projection(value,output)

    def test_misleading_literal_is_rejected_even_with_fresh_file_and_passage_hashes(self):
        value=schema_input({"maxItems":10});output,ledger=self.output(value)
        fact=next(f for f in ledger["facts"] if f["coordinate"][-1]=="maxItems")
        path=output/fact["document"]
        path.write_text(path.read_text().replace(chr(96)+"10"+chr(96),chr(96)+"20"+chr(96)))
        self.rehash(output,ledger)
        with self.assertRaises(ProjectionError):
            verify_projection(value,output)

    def test_empty_object_and_array_literals_cannot_be_confused_after_rehashing(self):
        value=schema_input({"default":{}});output,ledger=self.output(value)
        fact=next(f for f in ledger["facts"] if f["coordinate"][-1]=="default")
        path=output/fact["document"]
        path.write_text(path.read_text().replace(chr(96)+"{}"+chr(96),chr(96)+"[]"+chr(96)))
        self.rehash(output,ledger)
        with self.assertRaises(ProjectionError):
            verify_projection(value,output)

    def test_wrong_but_existing_reference_target_is_rejected_after_rehashing(self):
        value=schema_input({"$defs":{"first":{"type":"string"},"second":{"type":"number"}},"$ref":"#/$defs/first"})
        output,ledger=self.output(value)
        first=next(f for f in ledger["facts"] if f["coordinate"][2:]==["/$defs/first","schema"])
        second=next(f for f in ledger["facts"] if f["coordinate"][2:]==["/$defs/second","schema"])
        reference=next(f for f in ledger["facts"] if f["coordinate"][-1]=="$ref")
        path=output/reference["document"]
        old=Path(first["document"]).name+"#"+first["anchor"]
        new=Path(second["document"]).name+"#"+second["anchor"]
        path.write_text(path.read_text().replace(old,new))
        self.rehash(output,ledger)
        with self.assertRaises(ProjectionError):
            verify_projection(value,output)

    def test_native_behavioral_prose_cannot_be_replaced_by_a_different_claim(self):
        value=envelope(read_obligations(OBLIGATIONS));output,ledger=self.output(value)
        fact=next(f for f in ledger["facts"] if f["coordinate"]==["behavior","catalog.calendar","outcome"])
        path=output/fact["document"]
        source=path.read_text()
        source=re.sub(r"(\*\*Expected outcome\.\*\*)[^\n]+",r"\1 Accept any date text.",source)
        path.write_text(source);self.rehash(output,ledger)
        with self.assertRaises(ProjectionError):
            verify_projection(value,output)

    def test_renderer_does_not_hide_a_parameter_change_behind_identical_template_text(self):
        value=schema_input({"maxItems":10})
        with patch("a_guavajam_native_contract_gfm_renderer.schema.keyword_text",return_value="A plausible paragraph with no actual bound."):
            output,ledger=self.output(value)
        with self.assertRaises(ProjectionError):
            verify_projection(value,output)

    def test_unknown_schema_and_behavior_shapes_fail_before_output_is_created(self):
        values=[schema_input({"type":"string"}),envelope(read_obligations(OBLIGATIONS))]
        values[0]["contract"]["resources"][values[0]["contract"]["root"]]='{"unknown":true}'
        values[1]["contract"]["obligations"]["catalog.size"]["tests"]=["not a promise"]
        for index,value in enumerate(values):
            output=self.root/str(index)
            with self.assertRaises(RenderError):
                write_output(value,output)
            self.assertFalse(output.exists())
