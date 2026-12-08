"""Native S3 configuration is consumed without credential discovery or storage effects."""
import copy
from dataclasses import replace
import os
import unittest
from unittest.mock import patch

from guavajam import s3
from guavajam.asset_policy import AssetError
from guavajam.contracts.s3 import STRUCTURE,OBLIGATIONS
from guavajam.structural_schema import StructuralValidator
from guavajam_test_support.storage_fixture import VALUES


class S3ConfigurationContractTests(unittest.TestCase):
    def test_required_keys_choices_and_string_shapes_follow_the_owned_schema(self):
        self.assertIs(STRUCTURE,s3.STRUCTURE)
        self.assertIs(OBLIGATIONS,s3.OBLIGATIONS)
        for name in STRUCTURE["required"]:
            values=dict(VALUES);values.pop(name)
            with self.subTest(missing=name),self.assertRaises(AssetError):s3.S3Config.from_values(values)
        for name,values in {
            "S3_ENDPOINT":[None,False,1,[]],
            "S3_ADDRESSING_STYLE":["automatic",True,1],
            "S3_VERSIONING":["auto","ON",False,1],
            "S3_OBJECT_LOCK":["yes",True],
            "S3_CONDITIONAL_WRITES":["yes",0],
        }.items():
            for value in values:
                with self.subTest(field=name,value=value),self.assertRaises(AssetError):
                    s3.S3Config.from_values(dict(VALUES)|{name:value})
        changed=copy.deepcopy(STRUCTURE)
        changed["properties"]["S3_BUCKET"]["minLength"]=100
        with patch.object(s3,"_STRUCTURAL",StructuralValidator(changed)),self.assertRaises(AssetError):
            s3.S3Config.from_values(VALUES)

    def test_optional_defaults_and_enabled_interpretation_are_native_runtime_inputs(self):
        original=copy.deepcopy(VALUES)
        config=s3.S3Config.from_values(VALUES)
        self.assertEqual("",config.session_token);self.assertEqual("path",config.addressing_style)
        self.assertFalse(config.versioning);self.assertFalse(config.object_lock);self.assertFalse(config.conditional_writes)
        changed=copy.deepcopy(STRUCTURE)
        changed["properties"]["S3_ADDRESSING_STYLE"]["default"]="virtual"
        changed["properties"]["S3_VERSIONING"]["default"]="on"
        with patch.object(s3,"STRUCTURE",changed),patch.object(s3,"_STRUCTURAL",StructuralValidator(changed)):
            config=s3.S3Config.from_values(VALUES)
            self.assertEqual("virtual",config.addressing_style);self.assertTrue(config.versioning)
        declaration=replace(OBLIGATIONS["storage.s3-configuration"],parameters=(("enabled_value","off"),))
        with patch.dict(s3.OBLIGATIONS,{"storage.s3-configuration":declaration}):
            config=s3.S3Config.from_values(VALUES)
            self.assertTrue(config.versioning);self.assertTrue(config.object_lock);self.assertTrue(config.conditional_writes)
        self.assertEqual(original,VALUES)

    def test_mapping_selection_ignores_unrelated_keys_environment_and_storage_without_mutation(self):
        values=dict(VALUES)|{"UNRELATED_LITERAL":"unused"}
        original=copy.deepcopy(values)
        with patch.dict(os.environ,{"S3_ENDPOINT":"https://unselected.example.test","S3_ACCESS_KEY_ID":"unselected"}):
            with patch("guavajam.s3.urllib.request.build_opener",side_effect=AssertionError("configuration must not probe")):
                config=s3.S3Config.from_values(values)
        self.assertEqual(VALUES["S3_ENDPOINT"],config.endpoint)
        self.assertEqual(VALUES["S3_ACCESS_KEY_ID"],config.access_key)
        self.assertEqual(original,values)

    def test_endpoint_boundary_and_controlled_native_scheme_change_are_consumed(self):
        for endpoint in ("http://objects.example.test","https://user@objects.example.test",
                         "https://objects.example.test/path","https://objects.example.test/?query",
                         "https://objects.example.test/#fragment","https://objects.example.test:0",
                         "https://objects.example.test:65536","https://objects.example.test/%2f",
                         "https://objects.example.test\\bad","https://objects.example.test\n"):
            with self.subTest(endpoint=endpoint),self.assertRaises(AssetError):
                s3.S3Config.from_values(dict(VALUES)|{"S3_ENDPOINT":endpoint})
        declaration=OBLIGATIONS["storage.s3-endpoint"]
        changed=replace(declaration,parameters=tuple((name,"http" if name=="scheme" else value)
                                                    for name,value in declaration.parameters))
        with patch.dict(s3.OBLIGATIONS,{declaration.identifier:changed}):
            config=s3.S3Config.from_values(dict(VALUES)|{"S3_ENDPOINT":"http://objects.example.test"})
            self.assertEqual("http://objects.example.test",config.endpoint)
        for style in ("path","virtual"):
            values=dict(VALUES)|{"S3_ENDPOINT":"https://127.0.0.1:9443","S3_ADDRESSING_STYLE":style}
            if style=="path":s3.S3Config.from_values(values)
            else:
                with self.assertRaises(AssetError):s3.S3Config.from_values(values)

    def test_capability_dependency_and_a_controlled_native_requirement_change_are_consumed(self):
        values=dict(VALUES)|{"S3_OBJECT_LOCK":"on"}
        with self.assertRaises(AssetError):s3.S3Config.from_values(values)
        self.assertTrue(s3.S3Config.from_values(values|{"S3_VERSIONING":"on"}).object_lock)
        declaration=OBLIGATIONS["storage.s3-capability-dependency"]
        changed=replace(declaration,parameters=(("dependent_attribute","object_lock"),("required_attribute","conditional_writes")))
        with patch.dict(s3.OBLIGATIONS,{declaration.identifier:changed}):
            config=s3.S3Config.from_values(values|{"S3_CONDITIONAL_WRITES":"on"})
            self.assertTrue(config.object_lock);self.assertFalse(config.versioning)

    def test_write_only_credentials_never_appear_in_configuration_repr_or_validation_errors(self):
        values=dict(VALUES)|{"S3_SESSION_TOKEN":"synthetic-session"}
        protected=[values[name] for name,field in STRUCTURE["properties"].items() if field.get("writeOnly")]
        config=s3.S3Config.from_values(values)
        for value in protected:self.assertNotIn(value,repr(config))
        for changes in ({"S3_ENDPOINT":"https://"+values["S3_SESSION_TOKEN"]+"@objects.example.test"},
                        {"S3_VERSIONING":values["S3_SECRET_ACCESS_KEY"]},
                        {"S3_ACCESS_KEY_ID":None}):
            with self.assertRaises(AssetError) as raised:s3.S3Config.from_values(values|changes)
            for value in protected:self.assertNotIn(value,str(raised.exception))

    def test_explicit_values_round_trip_without_inventing_unselected_capabilities(self):
        for versioning,lock,conditional in (("off","off","off"),("on","off","on"),("on","on","off")):
            values=dict(VALUES)|{"S3_VERSIONING":versioning,"S3_OBJECT_LOCK":lock,"S3_CONDITIONAL_WRITES":conditional}
            config=s3.S3Config.from_values(values)
            self.assertEqual(config,s3.S3Config.from_values(config.values()))


if __name__=="__main__":
    unittest.main()
