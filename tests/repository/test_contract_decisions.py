"""Compatibility decisions bind exact old/new promises and affected semantic identities."""
import copy
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tools"))
from workspace import PROJECTS,CONTRACT_RENDERER_NAME
sys.path.insert(0,str(PROJECTS[CONTRACT_RENDERER_NAME]/"src"))
from guavajam.contracts.argparse import ArgumentParser
from release_contract.cli import read_parser
from release_contract.package import prepare
from release_contract.scope import Component,Scope
from release_contract import decisions

SCOPE=Scope((Component("example",".","python",frozenset()),),())


def fixture(converter=int):
    parser=ArgumentParser(description="Inspect an original fixture.")
    parser.add_argument("--count",type=converter,default=1)
    return prepare([{"schema":"guavajam.contract-render-input.v1","component":"example","version":"0.1.0",
                     "contract":read_parser(parser,["example"])}],scope=SCOPE)


class ContractDecisionTests(unittest.TestCase):
    def setUp(self):
        self.before,self.after=fixture(),fixture(float)
        self.plan=decisions.comparison(self.before,self.after,scope=SCOPE,previous_usage=[],current_usage=[])
        self.review={key:{"before":self.plan["comparison"]["before"]["normative"],
                          "after":self.plan["comparison"]["after"]["normative"],
                          "identities":item["identities"],"rationale":"Reviewed the original numeric conversion change."}
                     for key,item in self.plan["required"].items()}

    def check(self,review):
        return decisions.review(self.before,self.after,scope=SCOPE,previous_usage=[],current_usage=[],decisions=review)

    def test_review_records_the_exact_changed_native_fact_and_contract_digests(self):
        self.assertEqual(1,len(self.plan["required"]))
        self.assertEqual([["example","parameter","--count","converter"]],
                         next(iter(self.plan["required"].values()))["identities"])
        result=self.check(self.review)
        self.assertEqual(self.plan["comparison"]["before"],result["before"])
        self.assertEqual(self.plan["comparison"]["after"],result["after"])
        self.assertEqual(self.review,result["decisions"])

    def test_missing_stale_or_unowned_decisions_never_become_implicit_approval(self):
        for review in ({},{"unknown":next(iter(self.review.values()))},self.review|{"unknown":next(iter(self.review.values()))}):
            with self.subTest(keys=list(review)),self.assertRaises(ValueError):self.check(review)

    def test_review_reason_old_new_and_affected_identities_are_required_exactly(self):
        for field,value in (("rationale",""),("before","0"*64),("after","0"*64),
                            ("identities",[["other.fact"]])):
            changed=copy.deepcopy(self.review);next(iter(changed.values()))[field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):self.check(changed)

    def test_changed_native_value_cannot_reuse_an_earlier_review(self):
        later=fixture(str)
        with self.assertRaises(ValueError):
            decisions.review(self.before,later,scope=SCOPE,previous_usage=[],current_usage=[],decisions=self.review)

    def test_initial_contract_needs_an_explicit_bounded_reason(self):
        with self.assertRaises(ValueError):decisions.initial(self.before,scope=SCOPE,rationale="")
        result=decisions.initial(self.before,scope=SCOPE,rationale="This original fixture has no accepted predecessor.")
        self.assertEqual("initial-contract",result["kind"])
        self.assertEqual(self.plan["comparison"]["before"],result["contract"])

    def test_unchanged_contract_has_no_unclassified_change_or_stale_review(self):
        result=decisions.review(self.before,self.before,scope=SCOPE,previous_usage=[],current_usage=[],decisions={})
        self.assertEqual({},result["decisions"])
        self.assertEqual(result["before"],result["after"])
        with self.assertRaises(ValueError):
            decisions.review(self.before,self.before,scope=SCOPE,previous_usage=[],current_usage=[],decisions=self.review)

    def test_caller_cannot_erase_review_requirements_by_editing_a_comparison_display(self):
        self.plan["required"].clear()
        with self.assertRaises(ValueError):self.check({})
