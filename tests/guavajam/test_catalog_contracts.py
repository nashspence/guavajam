"""Catalog declarations govern runtime shape, byte limits and continuity behavior."""
import copy
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from guavajam import catalog
from guavajam.contracts.catalog import STRUCTURE, OBLIGATIONS, FORMAT_POLICY
from guavajam.contracts.behavior import Obligation, obligation_map
from guavajam.structural_schema import StructuralValidator, StructureError, SchemaProfileError


def fixture():
    return {"schema":"guavajam.catalog.v1","hash_algorithm":"sha1","tip":"a"*40,
            "editions":[{"revision":"a"*40,"tree":"b"*40,"published":"2026-12-05","message":"Observed.\n"}]}


class NativeCatalogTests(unittest.TestCase):
    def test_runtime_structural_constraints_follow_the_owned_declaration(self):
        value=fixture()
        changed=copy.deepcopy(STRUCTURE)
        changed["properties"]["editions"]["maxItems"]=0
        with patch.object(catalog,"_STRUCTURAL",StructuralValidator(changed,format_policy=FORMAT_POLICY)):
            with self.assertRaises(catalog.CatalogError): catalog.validate(value)
        changed=copy.deepcopy(STRUCTURE);changed["additionalProperties"]=True
        with patch.object(catalog,"_STRUCTURAL",StructuralValidator(changed,format_policy=FORMAT_POLICY)):
            self.assertEqual(value|{"annotation":"owned schema allows it"},catalog.validate(value|{"annotation":"owned schema allows it"}))
        with self.assertRaises(catalog.CatalogError): catalog.validate(value|{"annotation":"not in current declaration"})

    def test_utf8_message_bound_is_measured_in_bytes_and_unencodable_text_is_rejected(self):
        value=fixture();value["editions"][0]["message"]="é"*32768
        catalog.validate(value)
        value["editions"][0]["message"]+="é"
        with self.assertRaises(catalog.CatalogError):catalog.validate(value)
        value["editions"][0]["message"]="\ud800"
        with self.assertRaises(catalog.CatalogError):catalog.validate(value)
        changed=replace(OBLIGATIONS["catalog.message-bytes"],parameters=(("maximum_bytes",1),))
        with patch.dict(catalog.OBLIGATIONS,{"catalog.message-bytes":changed}):
            value=fixture();value["editions"][0]["message"]="é"
            with self.assertRaises(catalog.CatalogError):catalog.validate(value)

    def test_calendar_assertion_is_separate_from_the_schema_format_annotation(self):
        value=fixture();value["editions"][0]["published"]="2026-02-30"
        StructuralValidator(STRUCTURE,format_policy="annotation").validate(value)
        with self.assertRaises(catalog.CatalogError):catalog.validate(value)
        with self.assertRaises(SchemaProfileError):StructuralValidator(STRUCTURE,format_policy="assertion")

    def test_serializer_consumes_its_native_encoding_declaration_without_mutating_input(self):
        value=fixture();original=copy.deepcopy(value)
        expected=(json.dumps(value,sort_keys=True,ensure_ascii=False,indent=2)+"\n").encode()
        self.assertEqual(expected,catalog.encoded(value));self.assertEqual(value,original)
        declaration=replace(OBLIGATIONS["catalog.encoding"],
            parameters=(("json_options",(("sort_keys",False),("ensure_ascii",True),("indent",None))),("suffix","\n")))
        with patch.dict(catalog.OBLIGATIONS,{"catalog.encoding":declaration}):
            self.assertEqual((json.dumps(value,sort_keys=False,ensure_ascii=True,indent=None)+"\n").encode(),
                             catalog.encoded(value))

    def test_byte_limit_covers_both_input_and_canonical_representation(self):
        with patch.object(catalog,"MAX_BYTES",32):
            with self.assertRaises(catalog.CatalogError):catalog.validate(fixture())
            with tempfile.TemporaryDirectory() as directory:
                path=Path(directory)/"catalog.json";path.write_bytes(b" "*33)
                with self.assertRaises(catalog.CatalogError):catalog.read_catalog(path)

    def test_decoder_rejects_duplicate_members_and_nonfinite_tokens_before_validation(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"catalog.json"
            for raw in ('{"value":1,"value":2}', '{"value":NaN}', '{"value":Infinity}', '{"value":-Infinity}'):
                path.write_text(raw)
                with self.subTest(raw=raw),patch.object(catalog,"validate",side_effect=AssertionError("decoder must reject first")):
                    with self.assertRaises(catalog.CatalogError):
                        catalog.read_catalog(path)

    def test_declarations_require_scoped_nonempty_unique_semantic_identities(self):
        existing=OBLIGATIONS["catalog.encoding"]
        with self.assertRaises(ValueError):obligation_map(existing,existing)
        with self.assertRaises(ValueError):replace(existing,outcome="")
        with self.assertRaises(ValueError):replace(existing,conditions=())
        self.assertEqual(set(OBLIGATIONS),{record.identifier for record in OBLIGATIONS.values()})
