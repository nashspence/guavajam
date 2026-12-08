"""Native scoped promises remain independent from implementation and evidence."""
import copy
from dataclasses import replace
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tools"))
from workspace import PROJECTS, CONTRACT_RENDERER_NAME
sys.path.insert(0,str(PROJECTS[CONTRACT_RENDERER_NAME]/"src"))

from guavajam.contracts.catalog import OBLIGATIONS
from release_contract.behavior import read_obligations, reader_facts, normative_digest, compare


class BehaviorContractTests(unittest.TestCase):
    def test_real_catalog_promises_have_stable_independently_enumerated_native_facts(self):
        record=read_obligations(OBLIGATIONS)
        facts=dict(reader_facts(record))
        self.assertEqual(9,len(record["obligations"]))
        self.assertEqual(31,len(facts))
        self.assertEqual(65536,facts["behavior","catalog.message-bytes","parameter","maximum_bytes"]["value"])
        self.assertIn(("behavior","catalog.accepted-prefix","outcome"),facts)
        self.assertNotIn("tests",record)
        self.assertNotIn("implementation",record)

    def test_parameter_or_prose_changes_require_explicit_review_and_change_the_native_digest(self):
        before=read_obligations(OBLIGATIONS)
        for field,value in (("subject","Changed subject"),("outcome","Changed promise"),
                            ("conditions",("Changed conditions.",)),("parameters",(("maximum_bytes",1),))):
            changed=dict(OBLIGATIONS)
            changed["catalog.message-bytes"]=replace(changed["catalog.message-bytes"],**{field:value})
            after=read_obligations(changed)
            self.assertNotEqual(normative_digest(before),normative_digest(after))
            result=compare(before,after)
            self.assertEqual("review-required",result["status"])
            self.assertTrue(result["changes"])
        self.assertEqual("unchanged",compare(before,copy.deepcopy(before))["status"])

    def test_bindings_or_executed_evidence_cannot_silently_replace_a_normative_record(self):
        value=read_obligations(OBLIGATIONS)
        value["obligations"]["catalog.calendar"]["tests"]=["a source association"]
        with self.assertRaises(ValueError):
            list(reader_facts(value))
        with self.assertRaises(ValueError):
            read_obligations({"wrong.owner":OBLIGATIONS["catalog.calendar"]})
