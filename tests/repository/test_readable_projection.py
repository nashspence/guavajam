"""Native selection is independent of renderer accounting and actual parsed GFM."""
import copy
import importlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from workspace import PROJECTS, CONTRACT_RENDERER_NAME
sys.path.insert(0, str(PROJECTS[CONTRACT_RENDERER_NAME] / "src"))
from guavajam.contracts.cli import asset_versions
from guavajam.contracts.argparse import ArgumentParser
from release_contract.cli import read_parser
from release_contract.readable import verify_projection, ProjectionError
from a_guavajam_native_contract_gfm_renderer.render import write_output
from a_guavajam_native_contract_gfm_renderer.common import canonical, digest


def native(parser=None):
    return {"schema":"guavajam.contract-render-input.v1", "component":"guavajam", "version":"0.1.0",
            "contract":read_parser(parser or asset_versions(prog="guavajam asset-pin"), ["guavajam", "asset-pin"])}


class ReadableProjectionTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.output = self.root / "projection"
        self.value = native()
        self.ledger = write_output(self.value, self.output)

    def save(self):
        (self.output / "RENDERING.json").write_bytes(canonical(self.ledger))

    def test_material_native_parameter_changes_change_their_actual_readable_passages(self):
        variants = [
            {"type":float}, {"dest":"observations"}, {"required":True}, {"action":"append"},
            {"nargs":"*"}, {"default":2}, {"const":3}, {"choices":[1,2,3]},
            {"metavar":"OBSERVATIONS"}, {"help":"Count a revised observation set."},
        ]
        defaults = {"type":int,"dest":"count","required":False,"action":"store","nargs":"?",
                    "default":1,"const":2,"choices":[1,2],"metavar":"COUNT",
                    "help":"Count observations."}
        def declaration(overrides, aliases=False):
            parser = ArgumentParser(description="Parameter mutation fixture", epilog="Original native declaration.")
            arguments = defaults | overrides
            if arguments["nargs"] != "?":
                arguments.pop("const")
            parser.add_argument("--count", *(["-c"] if aliases else []), **arguments)
            return native(parser)
        base = declaration({})
        output = self.root / "baseline"; first = write_output(base, output)
        verify_projection(base, output)
        before = {tuple(f["coordinate"]):f for f in first["facts"]}
        for index, overrides in enumerate([*variants, {"aliases":True}]):
            value = declaration({} if "aliases" in overrides else overrides, aliases="aliases" in overrides)
            output = self.root / ("variant-" + str(index)); ledger = write_output(value, output)
            verify_projection(value, output)
            after = {tuple(f["coordinate"]):f for f in ledger["facts"]}
            self.assertEqual(before.keys(), after.keys())
            changed = [key for key in before if before[key]["native_sha256"] != after[key]["native_sha256"]]
            self.assertTrue(changed, overrides)
            for key in changed:
                with self.subTest(mutation=overrides, coordinate=key):
                    self.assertEqual((before[key]["document"],before[key]["anchor"]),
                                     (after[key]["document"],after[key]["anchor"]))
                    self.assertNotEqual(before[key]["passage_sha256"],after[key]["passage_sha256"])

    def test_native_action_families_aliases_groups_and_typed_values_are_all_citable(self):
        parser = ArgumentParser(description="Finite action families", epilog="Original fixture.")
        for name, action, kwargs in [
                ("store", "store", {"type":int,"default":2,"choices":[1,2]}),
                ("constant", "store_const", {"const":"stable"}),
                ("truth", "store_true", {}), ("falsehood", "store_false", {}),
                ("append", "append", {"type":float}), ("append-constant", "append_const", {"const":True}),
                ("count", "count", {}), ("extend", "extend", {"nargs":"+"}),
                ("version", "version", {"version":"0.1.0"}),
                ("explicit", "store", {"type":None,"default":None,"choices":[]})]:
            parser.add_argument("--" + name, action=action, **kwargs)
        group = parser.add_mutually_exclusive_group(required=True)
        group.add_argument("--first", action="store_true")
        group.add_argument("--second", action="store_true")
        commands = parser.add_subparsers(dest="command", required=True)
        commands.add_parser("inspect", aliases=["i"])
        value = native(parser)
        output = self.root / "actions"; ledger = write_output(value, output)
        result = verify_projection(value, output)
        self.assertEqual(len(ledger["facts"]), result["native_facts"])
        self.assertGreater(result["native_facts"], 150)
        self.assertTrue(any(f["coordinate"][-1] == "aliases" for f in ledger["facts"]))

    def test_positional_order_changes_the_actual_citable_passage_without_relocating_it(self):
        def declaration(names):
            parser = ArgumentParser()
            for name in names:
                parser.add_argument(name)
            return native(parser)
        before,after = declaration(["source","destination"]),declaration(["destination","source"])
        old_output,new_output = self.root / "old-order",self.root / "new-order"
        old,new = write_output(before,old_output),write_output(after,new_output)
        verify_projection(before,old_output); verify_projection(after,new_output)
        left = next(f for f in old["facts"] if f["coordinate"][-1] == "positional_order")
        right = next(f for f in new["facts"] if f["coordinate"][-1] == "positional_order")
        self.assertEqual((left["document"],left["anchor"]),(right["document"],right["anchor"]))
        self.assertNotEqual(left["native_sha256"],right["native_sha256"])
        self.assertNotEqual(left["passage_sha256"],right["passage_sha256"])
        from guavajam.supporting_gfm import load_gfm_record
        from guavajam.source_ast import walk
        for output,fact,names in ((old_output,left,["source","destination"]),(new_output,right,["destination","source"])):
            ast,anchors,_,_ = load_gfm_record(output / fact["document"],root=output)
            block = ast["blocks"][anchors[fact["anchor"]]]
            self.assertEqual(names,[json.loads(node["c"][1]) for node in walk(block) if node.get("t") == "Code"])

    def test_real_native_asset_pin_has_complete_independently_enumerated_readable_coverage(self):
        result = verify_projection(self.value, self.output)
        self.assertEqual(54, result["native_facts"])
        self.assertEqual(1, result["documents"])
        self.assertEqual("cli-readable-projection", result["qualification_scope"])

    def test_omitted_native_field_duplicate_ownership_and_wrong_payload_fail(self):
        original = copy.deepcopy(self.ledger)
        for change in ("omit", "duplicate", "payload", "relocate", "unexpected"):
            with self.subTest(change=change):
                self.ledger = copy.deepcopy(original)
                if change == "omit": self.ledger["facts"].pop()
                if change == "duplicate": self.ledger["facts"].append(self.ledger["facts"][0])
                if change == "payload": self.ledger["facts"][0]["native_sha256"] = "0" * 64
                if change == "relocate": self.ledger["facts"][0]["anchor"] = "contract-" + "0" * 64
                if change == "unexpected": self.ledger["facts"][0]["coordinate"].append("unowned")
                self.save()
                with self.assertRaises(ProjectionError): verify_projection(self.value, self.output)

    def test_complete_reading_locations_are_independent_of_native_fact_identity(self):
        old = self.ledger["facts"][0]["document"]
        new = "content/supporting/spec-cli-" + "0" * 64 + ".md"
        source=(self.output/old).read_text().replace(Path(old).name,Path(new).name)
        (self.output/old).unlink();(self.output/new).write_text(source)
        self.ledger["files"].pop(old);self.ledger["files"][new]=digest(source.encode())
        for fact in self.ledger["facts"]:fact["document"]=new
        self.save()
        result=verify_projection(self.value,self.output)
        self.assertEqual(54,result["native_facts"])
        self.assertEqual(1,result["documents"])

    def test_new_native_semantics_cannot_reuse_a_previous_projection(self):
        changed = copy.deepcopy(self.value)
        changed["contract"]["parameters"][0]["converter"] = {"kind":"builtin", "identity":"integer"}
        with self.assertRaises(ProjectionError): verify_projection(changed, self.output)

    def test_extra_files_and_even_empty_unowned_directories_fail(self):
        for path in (self.output / "extra.json", self.output / "extra"):
            if path.suffix: path.write_text("{}")
            else: path.mkdir()
            with self.assertRaises(ProjectionError): verify_projection(self.value, self.output)
            if path.is_file(): path.unlink()
            else: path.rmdir()

    def test_real_parser_rejects_fake_anchor_in_fenced_example_even_after_rehashing(self):
        fact = self.ledger["facts"][0]
        path = self.output / fact["document"]
        source = path.read_text()
        start = '<a name="' + fact["anchor"] + '"></a>'
        ticks = chr(96) * 3
        source = source.replace(start, ticks + "\n" + start + "\n" + ticks)
        path.write_text(source)
        self.ledger["files"][fact["document"]] = digest(path.read_bytes()); self.save()
        with self.assertRaises(ProjectionError): verify_projection(self.value, self.output)

    def test_valid_but_unowned_real_anchor_is_rejected_after_rehashing(self):
        fact = self.ledger["facts"][0]
        path = self.output / fact["document"]
        path.write_text(path.read_text() + '\n<a name="unowned"></a>\n\nUnowned claim.\n')
        self.ledger["files"][fact["document"]] = digest(path.read_bytes()); self.save()
        with self.assertRaises(ProjectionError): verify_projection(self.value, self.output)

    def test_source_bytes_and_passage_bytes_are_checked_separately(self):
        fact = self.ledger["facts"][0]; path = self.output / fact["document"]
        source=path.read_text();marker='<a name="'+fact["anchor"]+'"></a>\n\n'
        head,tail=source.split(marker,1);statement,remainder=tail.split('\n',1)
        path.write_text(head+marker+statement.replace("**","__",2)+'\n'+remainder)
        with self.assertRaises(ProjectionError): verify_projection(self.value, self.output)
        self.ledger["files"][fact["document"]] = digest(path.read_bytes()); self.save()
        with self.assertRaises(ProjectionError): verify_projection(self.value, self.output)

    def test_display_prose_changes_do_not_move_native_citation_coordinates(self):
        parser = ArgumentParser(description="Before", epilog="Context")
        parser.add_argument("--count", type=int)
        first = native(parser)
        output = self.root / "first"; left = write_output(first, output)
        verify_projection(first, output)
        parser.description = "After"; second = native(parser)
        output = self.root / "second"; right = write_output(second, output)
        verify_projection(second, output)
        self.assertEqual([(f["coordinate"],f["document"],f["anchor"]) for f in left["facts"]],
                         [(f["coordinate"],f["document"],f["anchor"]) for f in right["facts"]])
        self.assertNotEqual(left["files"], right["files"])
