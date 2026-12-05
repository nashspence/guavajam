"""Untrusted inert record framing rejects wrong types without reading files or executing tools."""
import copy
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tools"))
from workspace import PROJECTS,CONTRACT_RENDERER_NAME
sys.path.insert(0,str(PROJECTS[CONTRACT_RENDERER_NAME]/"src"))
from guavajam.contracts.encoding import PROFILE
from release_contract import decisions,package,record


def original(*,initial=False):
    identities={"native_payload":"a"*64,"normative":"b"*64}
    decision={"before":identities["normative"],"after":identities["normative"],
              "identities":[["original","fact"]],"rationale":"Original inert framing fixture."}
    compatibility=({"kind":"initial-contract","contract":identities,"rationale":"Explicit initial fixture."}
        if initial else {"profile":decisions.PROFILE,"comparison_sha256":"c"*64,
            "before":identities,"after":copy.deepcopy(identities),"decisions":{"d"*64:decision}})
    return {"schema":record.SCHEMA,"encoding":PROFILE,"qualification_scope":package.SCOPE,
            "preparation_sha256":"e"*64,"publication_sha256":"f"*64,"direction":"accepted-input",
            "baseline":None if initial else "0"*64,"compatibility":compatibility}


class RecordShapeTests(unittest.TestCase):
    def test_initial_and_predecessor_framing_is_inert_and_grants_no_authority(self):
        for initial in (False,True):
            value=original(initial=initial)
            self.assertIs(value,record.validate(value))
            self.assertNotIn("release_authorized",value)

    def test_wrong_nested_types_and_unowned_decision_fields_fail_as_controlled_validation_errors(self):
        mutations=[
            lambda v:v.update(direction=[]),
            lambda v:v.update(baseline=False),
            lambda v:v.update(preparation_sha256={}),
            lambda v:v.update(compatibility=[]),
            lambda v:v["compatibility"].update(before=[]),
            lambda v:v["compatibility"].update(after=None),
            lambda v:v["compatibility"].update(decisions=[]),
            lambda v:v["compatibility"].update(before={}),
            lambda v:v["compatibility"]["decisions"].update({"unqualified":{}}),
            lambda v:v["compatibility"]["decisions"]["d"*64].update(identities=[True]),
            lambda v:v["compatibility"]["decisions"]["d"*64].update(identities=[[False]]),
            lambda v:v["compatibility"]["decisions"]["d"*64].update(identities=[]),
            lambda v:v["compatibility"]["decisions"]["d"*64].update(rationale=""),
            lambda v:v["compatibility"]["decisions"]["d"*64].update(before="a"*64),
            lambda v:v["compatibility"]["decisions"]["d"*64].update(unowned=True),
        ]
        for number,mutate in enumerate(mutations):
            value=original();mutate(value)
            with self.subTest(mutation=number),self.assertRaises(ValueError):
                record.validate(value)
