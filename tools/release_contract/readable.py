"""Independently reconcile typed native facts with actual parsed, citable GFM passages."""
import json
from pathlib import Path
import re

from guavajam.supporting_gfm import load_gfm_record
from guavajam.supporting_metadata import split_frontmatter
from guavajam.source_ast import walk, plain_text
from decimal import Decimal


class ProjectionError(ValueError):
    pass


def verify_projection(native_input, output):
    # This is developer qualification tooling. The native enumerator above and
    # the optional renderer's fact selection are independent. Only the explicit
    # encoding, native-profile validation and coordinate codecs are shared.
    from a_guavajam_native_contract_gfm_renderer.common import (
        INPUT_SCHEMA, LEDGER_SCHEMA, ENCODING, MAX_LEDGER_BYTES, canonical, digest, anchor, document_path, exact_fields)
    from a_guavajam_native_contract_gfm_renderer.render import unique

    output = Path(output).absolute()
    if not output.is_dir() or output.resolve() != output:
        raise ProjectionError("projection output must be a canonical directory")
    ledger_path = output / "RENDERING.json"
    if ledger_path.is_symlink() or not ledger_path.is_file() or ledger_path.stat().st_size > MAX_LEDGER_BYTES:
        raise ProjectionError("projection ledger is missing or outside the finite profile")
    try:
        ledger = json.loads(ledger_path.read_text(encoding="utf-8"), object_pairs_hook=unique)
        exact_fields(native_input, {"schema", "component", "version", "contract"})
        exact_fields(ledger, {"schema", "encoding", "component", "version", "input_sha256", "files", "facts"})
        if (native_input["schema"] != INPUT_SCHEMA or ledger["schema"] != LEDGER_SCHEMA
                or ledger["encoding"] != ENCODING
                or any(ledger[key] != native_input[key] for key in ("component", "version"))
                or ledger["input_sha256"] != digest(canonical(native_input))):
            raise ProjectionError("projection is not bound to these native inputs")
        if type(ledger["files"]) is not dict or type(ledger["facts"]) is not list:
            raise ProjectionError("unsupported projection ledger")
        from . import cli, schema, behavior
        readers = {"guavajam.argparse.v1":("cli",cli),
                   "guavajam.json-schema.v1":("json-schema",schema),
                   "guavajam.behavior.v1":("behavior",behavior)}
        kind, reader = readers[native_input["contract"]["profile"]]
        subjects = reader.reader_subjects(native_input["contract"])
        expected_links = (schema.reader_links(native_input["contract"]) if kind == "json-schema" else {})
        native, values = {}, {}
        for coordinate, value in reader.reader_facts(native_input["contract"]):
            if coordinate in native:
                raise ProjectionError("ambiguous native fact identity")
            native[coordinate] = digest(canonical(value))
            values[coordinate] = value
        if subjects.keys() != native.keys():
            raise ProjectionError("native document ownership differs from native fact coverage")
        facts, per_document, targets = {}, {}, set()
        for fact in ledger["facts"]:
            exact_fields(fact, {"coordinate", "document", "anchor", "native_sha256", "passage_sha256"})
            if (type(fact["coordinate"]) is not list or not fact["coordinate"]
                    or any(type(part) is not str for part in fact["coordinate"])):
                raise ProjectionError("invalid native fact coordinate")
            coordinate = tuple(fact["coordinate"])
            if coordinate in facts:
                raise ProjectionError("duplicate projection fact ownership")
            target = (fact["document"], fact["anchor"])
            if target in targets:
                raise ProjectionError("multiple native facts claim one passage")
            targets.add(target)
            if (coordinate not in native or native[coordinate] != fact["native_sha256"]
                    or fact["anchor"] != anchor(native_input["component"], coordinate)
                    or fact["document"] != document_path(native_input["component"],kind,subjects[coordinate])):
                raise ProjectionError("stale, unexpected or relocated native fact")
            facts[coordinate] = fact
            per_document.setdefault(fact["document"], []).append(fact)
        if facts.keys() != native.keys():
            raise ProjectionError("incomplete native fact coverage")
        if ledger["files"].keys() != per_document.keys():
            raise ProjectionError("unowned or missing projection document")

        actual = set()
        for path in output.rglob("*"):
            if path.is_symlink() or not (path.is_file() or path.is_dir()):
                raise ProjectionError("projection inventory contains a nonregular path")
            if path.is_file():
                actual.add(path.relative_to(output).as_posix())
            elif path.relative_to(output).as_posix() not in {"content", "content/supporting"}:
                raise ProjectionError("unowned projection directory")
        if actual != ledger["files"].keys() | {"RENDERING.json"}:
            raise ProjectionError("projection inventory differs from the complete owned set")

        for name, expected_hash in ledger["files"].items():
            if not re.fullmatch(r"content/supporting/spec-" + kind + r"-[0-9a-f]{64}[.]md", name):
                raise ProjectionError("invalid projection document path")
            path = output / name
            ast, anchors, source_hash, _ = load_gfm_record(path, root=output)
            if source_hash != expected_hash:
                raise ProjectionError("projection source changed")
            raw = path.read_text(encoding="utf-8")
            _, fields, body = split_frontmatter(raw)
            if dict(fields) != {"type":"spec", "spec-type":kind, "basis":"generated",
                                "component":native_input["component"], "version":native_input["version"]}:
                raise ProjectionError("projection spec classification differs")
            owned = {fact["anchor"] for fact in per_document[name]}
            if set(anchors) != owned | {"metadata"} or len(ast["blocks"]) != len(owned) + 2:
                raise ProjectionError("actual GFM anchors differ from independent fact coverage")
            if any(ast["blocks"][anchors[target]]["t"] != "Para" for target in owned):
                raise ProjectionError("native fact does not point to a readable paragraph")
            for fact in per_document[name]:
                coordinate = tuple(fact["coordinate"])
                block = ast["blocks"][anchors[fact["anchor"]]]
                links = [node["c"][2][0] for node in walk(block) if node.get("t") == "Link"]
                expected = []
                for target_coordinate in expected_links.get(coordinate, []):
                    target_fact = facts[target_coordinate]
                    expected.append(Path(target_fact["document"]).name + "#" + target_fact["anchor"])
                if links != expected:
                    raise ProjectionError("readable native relationships link to the wrong passages")
                if kind == "json-schema" and coordinate[1] != "profile":
                    payload = values[coordinate]
                    if payload.get("kind") in {"text","number","boolean","null","array","object"} and coordinate[-1] != "schema":
                        verify_json_literals(payload, block)
                if kind == "behavior" and len(coordinate) == 3 and coordinate[-1] in {"subject","conditions","outcome"}:
                    expected_text = values[coordinate]
                    if coordinate[-1] == "conditions":
                        expected_text = " ".join(expected_text)
                    label = {"subject":"Subject.", "conditions":"Applies when.", "outcome":"Expected outcome."}[coordinate[-1]]
                    if " ".join(plain_text(block).split()) != " ".join((label + " " + expected_text).split()):
                        raise ProjectionError("readable behavioral prose differs from its native promise")
            metadata_prefix = '<a name="metadata"></a>\n\n'
            if not body.startswith(metadata_prefix):
                raise ProjectionError("unsupported projection source framing")
            body = body[len(metadata_prefix):]
            passages, cursor = {}, 0
            pattern = re.compile(r'<a name="(contract-[0-9a-f]{64})"></a>\n\n([^\n]+)\n(?:\n|$)')
            for match in pattern.finditer(body):
                if match.start() != cursor or match[1] in passages:
                    raise ProjectionError("ambiguous projection source passage")
                cursor = match.end()
                passages[match[1]] = digest((match[2] + "\n").encode("utf-8"))
            if cursor != len(body) or passages.keys() != owned:
                raise ProjectionError("unowned or malformed projection source passage")
            if any(passages[f["anchor"]] != f["passage_sha256"] for f in per_document[name]):
                raise ProjectionError("projection passage differs from the recorded bytes")
        return {"qualification_scope":kind + "-readable-projection", "native_facts":len(native),
                "documents":len(ledger["files"]), "input_sha256":ledger["input_sha256"],
                "ledger_sha256":digest(ledger_path.read_bytes())}
    except ProjectionError:
        raise
    except (ValueError, TypeError, KeyError, OSError, UnicodeError) as exc:
        raise ProjectionError("unsupported or invalid readable projection") from exc

def verify_json_literals(payload, block):
    """Decode the actual GFM code span, including empty and nested JSON containers."""
    from a_guavajam_native_contract_gfm_renderer.schema_profile import literal
    codes = [node["c"][1] for node in walk(block) if node.get("t") == "Code"]
    if len(codes) != 1:
        raise ProjectionError("readable native literal requires one exact inline JSON value")
    decoded = json.loads(codes[0],parse_float=Decimal)
    if literal(decoded) != payload:
        raise ProjectionError("readable literal value differs from its typed native value")
