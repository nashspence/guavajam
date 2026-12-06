"""Canonical native payloads retain promises and keep evidence and provenance separate."""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from workspace import PROJECTS, CONTRACT_RENDERER_NAME
sys.path.insert(0, str(PROJECTS[CONTRACT_RENDERER_NAME] / "src"))
from guavajam.contracts.argparse import ArgumentParser
from guavajam.contracts.catalog import OBLIGATIONS
from release_contract import cli, schema, behavior, package
from release_contract.scope import Component, Scope
from a_guavajam_native_contract_gfm_renderer.common import INPUT_SCHEMA, canonical

SCOPE = Scope((Component("example", ".", "python", frozenset()),
               Component("other", "other", "python", frozenset())), ())


def envelope(contract, component="example"):
    return {"schema":INPUT_SCHEMA, "component":component, "version":"0.1.0", "contract":contract}


def fixture_usage(direction='accepted-input'):
    return [{'component':'example','root':'urn:example:document:v1','directions':[direction]}]


def original():
    parser = ArgumentParser(description="Inspect a selected input.", epilog="No source is modified.")
    parser.add_argument("source")
    parser.add_argument("--mode", choices=["brief", "complete"], default="brief")
    return [
        envelope(cli.read_parser(parser, ["example", "inspect"])),
        envelope(schema.read_resources({"urn:example:document:v1":'{"type":"array","maxItems":10}'},
                                       "urn:example:document:v1")),
        envelope(behavior.read_obligations(OBLIGATIONS)),
    ]


class ContractPackageTests(unittest.TestCase):
    def test_one_bounded_payload_is_order_independent_and_detached_from_inputs(self):
        values = original()
        value = package.prepare(values, scope=SCOPE)
        self.assertEqual(value, package.prepare(list(reversed(values)), scope=SCOPE))
        self.assertEqual(value, package.validate(copy.deepcopy(value), scope=SCOPE))
        self.assertEqual("selected-native-subjects", value["qualification_scope"])
        self.assertEqual({cli.PROFILE:cli.PROJECTION_PROFILE, schema.PROFILE:schema.PROJECTION_PROFILE,
                          behavior.PROFILE:behavior.PROJECTION_PROFILE}, value["projection_profiles"])
        self.assertEqual(3, len(value["components"]["example"]["native"]))
        values[0]["contract"]["description"]["value"] = "An external mutation"
        self.assertNotEqual(values[0]["contract"], value["components"]["example"]["native"][1])
        serialized = canonical(value)
        for forbidden in ("source_revision", "artifacts", "executed", "test_results", "normative_facts"):
            self.assertNotIn(forbidden.encode(), serialized)

    def test_behavior_source_grouping_is_audit_not_a_second_normative_identity(self):
        values = original()
        record = values[-1]["contract"]
        first = copy.deepcopy(record); second = copy.deepcopy(record)
        first["obligations"] = dict(list(record["obligations"].items())[:4])
        second["obligations"] = dict(list(record["obligations"].items())[4:])
        whole = package.prepare(values, scope=SCOPE)
        split = package.prepare([*values[:-1],envelope(second),envelope(first)], scope=SCOPE)
        self.assertEqual(whole, split)
        self.assertEqual(package.digests(whole, scope=SCOPE), package.digests(split, scope=SCOPE))

    def test_duplicate_promises_are_rejected_even_when_bytes_and_declared_owner_match(self):
        values = original()
        for index in range(3):
            with self.subTest(profile=values[index]["contract"]["profile"]), self.assertRaises(package.PackageError):
                package.prepare([*values,copy.deepcopy(values[index])], scope=SCOPE)
        duplicate = copy.deepcopy(values)
        duplicate[0]["contract"]["parameters"].append(copy.deepcopy(duplicate[0]["contract"]["parameters"][0]))
        with self.assertRaises(package.PackageError):
            package.prepare(duplicate, scope=SCOPE)

    def test_distinct_schema_roots_have_distinct_profile_coordinates_and_no_copied_shared_facts(self):
        first = schema.read_resources({"urn:example:first:v1":'{"type":"string"}'}, "urn:example:first:v1")
        second = schema.read_resources({"urn:example:second:v1":'{"type":"number"}'}, "urn:example:second:v1")
        value = package.prepare([envelope(first),envelope(second)], scope=SCOPE)
        self.assertEqual(2, len(value["components"]["example"]["native"]))
        common = "urn:example:shared:v1"
        first = schema.read_resources({first["root"]:'{"$ref":"' + common + '"}',common:"true"},first["root"])
        second = schema.read_resources({second["root"]:'{"$ref":"' + common + '"}',common:"true"},second["root"])
        with self.assertRaisesRegex(package.PackageError,"one native fact"):
            package.prepare([envelope(first),envelope(second)], scope=SCOPE)

    def test_another_component_is_an_explicit_distinct_owner_not_an_implicit_alias(self):
        record = original()[0]["contract"]
        value = package.prepare([envelope(record),envelope(record,"other")], scope=SCOPE)
        self.assertEqual({"example","other"}, set(value["components"]))
        with self.assertRaisesRegex(package.PackageError,"unowned"):
            package.prepare([envelope(record,"unknown")], scope=SCOPE)

    def test_missing_unknown_stale_or_overclaiming_package_fields_fail(self):
        base = package.prepare(original(), scope=SCOPE)
        mutations = [
            lambda v:v.update(qualification_scope="complete-release"),
            lambda v:v.update(schema="guavajam.contract-package.v2"),
            lambda v:v.update(evidence={"passed":True}),
            lambda v:v["projection_profiles"].update({cli.PROFILE:"unknown"}),
            lambda v:v["projection_profiles"].pop(cli.PROFILE),
            lambda v:v["components"]["example"].update(source_revision="a" * 40),
            lambda v:v["components"]["example"]["native"].reverse(),
            lambda v:v["components"]["example"].update(version="01.0.0"),
            lambda v:v.update(components={}),
        ]
        for index, mutate in enumerate(mutations):
            value = copy.deepcopy(base); mutate(value)
            with self.subTest(mutation=index), self.assertRaises(package.PackageError):
                package.validate(value, scope=SCOPE)

    def test_unknown_nested_native_semantics_and_invalid_typed_values_fail_before_rendering(self):
        mutations = [
            lambda v:v[0]["contract"]["parameters"][0].update(unknown=True),
            lambda v:v[0]["contract"]["parameters"][0].update(action="unqualified"),
            lambda v:v[0]["contract"]["parameters"][0]["default"].update(
                value={"kind":"integer","value":True}),
            lambda v:v[0]["contract"].update(positional_order=[]),
            lambda v:v[-1]["contract"]["obligations"]["catalog.calendar"].update(tests=["a test"]),
            lambda v:v[-1]["contract"]["obligations"]["catalog.calendar"].update(conditions=[]),
            lambda v:v[-1]["contract"]["obligations"]["catalog.size"]["parameters"].update(
                maximum_bytes={"kind":"float","hex":"nan"}),
            lambda v:v[1]["contract"].update(format_policy="automatic"),
        ]
        for index, mutate in enumerate(mutations):
            values = original(); mutate(values)
            with self.subTest(mutation=index), self.assertRaises(package.PackageError):
                package.prepare(values, scope=SCOPE)

    def test_schema_presentation_and_audit_change_payload_without_changing_normative_promises(self):
        values = original()
        before = package.prepare(values, scope=SCOPE)
        record = values[1]["contract"]; uri = record["root"]
        record["resources"][uri] = '{ "maxItems":10, "type":"array", "title":"Another title", "$comment":"Audit" }'
        after = package.prepare(values, scope=SCOPE)
        comparison = package.compare(before, after, scope=SCOPE, previous_usage=fixture_usage(),current_usage=fixture_usage())
        self.assertEqual("unchanged", comparison["status"])
        self.assertNotEqual(comparison["before"]["native_payload"], comparison["after"]["native_payload"])
        self.assertEqual(comparison["before"]["normative"], comparison["after"]["normative"])
        record["resources"][uri] = '{"maxItems":10,"type":"array","default":{"title":"Literal"}}'
        changed = package.prepare(values, scope=SCOPE)
        self.assertNotEqual(package.digests(before, scope=SCOPE)["normative"],
                            package.digests(changed, scope=SCOPE)["normative"])

    def test_cli_collection_order_is_not_positional_argument_order_or_operating_prose(self):
        values = original(); before = package.prepare(values, scope=SCOPE)
        values[0]["contract"]["parameters"].reverse()
        reordered = package.prepare(values, scope=SCOPE)
        self.assertEqual("unchanged", package.compare(before,reordered,scope=SCOPE,previous_usage=fixture_usage(),current_usage=fixture_usage())["status"])
        self.assertNotEqual(package.digests(before,scope=SCOPE)["native_payload"],
                            package.digests(reordered,scope=SCOPE)["native_payload"])
        values[0]["contract"]["context"]["value"] = "Sources may be modified."
        after = package.prepare(values,scope=SCOPE)
        result = package.compare(before,after,scope=SCOPE,previous_usage=fixture_usage(),current_usage=fixture_usage())
        self.assertEqual("review-required", result["status"])
        self.assertEqual("cli",result["changes"][0]["kind"])

    def test_known_schema_bound_direction_is_explicit_and_opposite_for_inputs_and_outputs(self):
        values = original(); before = package.prepare(values,scope=SCOPE)
        contract = values[1]["contract"]
        contract["resources"][contract["root"]] = '{"type":"array","maxItems":20}'
        after = package.prepare(values,scope=SCOPE)
        self.assertEqual("compatible",package.compare(before,after,scope=SCOPE,previous_usage=fixture_usage(),current_usage=fixture_usage())["status"])
        self.assertEqual("breaking",package.compare(before,after,scope=SCOPE,previous_usage=fixture_usage("emitted-output"),current_usage=fixture_usage("emitted-output"))["status"])
        for direction in ("unknown",None):
            with self.assertRaises(package.PackageError):
                package.compare(before,after,scope=SCOPE,previous_usage=fixture_usage(direction),current_usage=fixture_usage(direction))

    def test_behavior_addition_removal_and_version_applicability_cannot_be_auto_approved(self):
        values = original(); before = package.prepare(values,scope=SCOPE)
        variants = [
            values[:-1],
            [*values,envelope(cli.read_parser(ArgumentParser(),["example","other"]))],
            [value | {"version":"0.1.1"} for value in values],
        ]
        changed = copy.deepcopy(values)
        changed[-1]["contract"]["obligations"]["catalog.calendar"]["outcome"] = "A different calendar policy."
        variants.append(changed)
        for values in variants:
            with self.subTest(variants=variants.index(values)):
                after = package.prepare(values,scope=SCOPE)
                result = package.compare(before,after,scope=SCOPE,previous_usage=fixture_usage(),current_usage=fixture_usage())
                self.assertEqual("review-required",result["status"])
                self.assertTrue(result["changes"] or result["applicability"])

    def test_unclassified_normative_changes_are_never_reported_as_compatible(self):
        before = package.prepare(original(),scope=SCOPE)
        values = original(); values[0]["contract"]["context"]["value"] = "A changed operating promise."
        after = package.prepare(values,scope=SCOPE)
        with patch.object(cli,"compare",return_value={"status":"unchanged"}):
            result = package.compare(before,after,scope=SCOPE,previous_usage=fixture_usage(),current_usage=fixture_usage())
        self.assertEqual("review-required",result["status"])
        self.assertTrue(result["changes"])

    def test_finite_input_count_bytes_and_supported_native_profile_are_enforced(self):
        for values in ([], {}, [envelope({"profile":"unknown"})]):
            with self.assertRaises(package.PackageError):
                package.prepare(values,scope=SCOPE)
        with patch.object(package,"MAX_RECORDS",2), self.assertRaises(package.PackageError):
            package.prepare(original(),scope=SCOPE)
        with patch.object(package,"MAX_INPUT_BYTES",128), self.assertRaises(package.PackageError):
            package.prepare(original(),scope=SCOPE)

    def test_exact_canonical_bytes_reject_duplicate_members_floats_and_ambiguous_framing(self):
        value = package.prepare(original(),scope=SCOPE)
        raw = canonical(value)
        self.assertEqual(value,package.decode(raw,scope=SCOPE))
        duplicate = raw.replace(b'"schema":',b'"schema":"ignored","schema":',1)
        for malformed in (duplicate,b" " + raw,raw.rstrip(),b"\xef\xbb\xbf" + raw,
                          raw.replace(b'"version":"0.1.0"',b'"version":0.1',1),b"null",b"{"):
            with self.subTest(kind=malformed[:32]),self.assertRaises(package.PackageError):
                package.decode(malformed,scope=SCOPE)
        with patch.object(package,"MAX_INPUT_BYTES",1),self.assertRaises(package.PackageError):
            package.decode(raw,scope=SCOPE)

    def test_native_render_inputs_are_derived_from_the_single_validated_payload(self):
        value = package.prepare(original(),scope=SCOPE)
        inputs = list(package.render_inputs(value,scope=SCOPE))
        self.assertEqual(value,package.prepare(inputs,scope=SCOPE))
        self.assertEqual(3,len(inputs))
        inputs[0]["contract"]["obligations"].clear()
        self.assertEqual(9,len(value["components"]["example"]["native"][0]["obligations"]))
