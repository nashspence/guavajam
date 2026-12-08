"""Independently reconcile typed native facts with actual parsed, citable GFM passages."""
import json
from pathlib import Path
import re

from guavajam.supporting_gfm import load_gfm_record
from guavajam.supporting_metadata import split_frontmatter
from guavajam.source_ast import walk
from .readable_semantics import cli_roles, verify_semantics


class ProjectionError(ValueError):
    pass


def verify_reading_context(block,spec,links):
    """Read finite navigation and headings independently of rendering text."""
    from .readable_semantics import Passage
    if spec["kind"]=="heading":
        if (block["t"]!="Header" or block["c"][0]!=spec["level"]
                or any(node["t"] not in {"Header","Str","Space","SoftBreak"} for node in walk(block))):
            raise ProjectionError("unsupported native reading heading")
        passage=Passage({"t":"Para","c":block["c"][2]})
        if passage.text!=" ".join(spec["text"].split()):
            raise ProjectionError("reading heading differs from its native subject")
        return
    passage=Passage(block);passage.need("Related. ")
    actual=[passage.token("L")]
    while passage.take("; "):actual.append(passage.token("L"))
    passage.need(".");passage.end()
    if actual!=links:raise ProjectionError("reading navigation differs from native relationships")


def verify_projection(native_input, output):
    # This is developer qualification tooling. The native enumerator above and
    # the optional renderer's fact selection are independent. Only the explicit
    # encoding, native-profile validation and coordinate codecs are shared.
    from a_guavajam_native_contract_gfm_renderer.common import (
        INPUT_SCHEMA, LEDGER_SCHEMA, ENCODING, MAX_LEDGER_BYTES, canonical, digest, anchor, context_anchor, document_path, exact_fields)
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
        from . import schema
        from .native import reader as native_reader
        kind, reader = native_reader(native_input["contract"])
        roles = cli_roles(native_input["contract"]) if kind == "cli" else {}
        if kind=="json-schema":
            graph=schema.Graph(native_input["contract"])
            subjects=schema._reader_subjects(graph)
            contexts=schema._reader_contexts(graph)
            expected_links=schema._reader_links(graph)
            native_facts=schema._reader_facts(graph)
        else:
            subjects=reader.reader_subjects(native_input["contract"])
            contexts=reader.reader_contexts(native_input["contract"]) if kind=="cli" else {}
            expected_links={}
            native_facts=reader.reader_facts(native_input["contract"])
        context_specs={context_anchor(native_input["component"],kind,subject,role):spec
                       for (subject,role),spec in contexts.items()}
        context_subjects={context_anchor(native_input["component"],kind,subject,role):subject
                          for subject,role in contexts}
        context_owners={};context_blocks=[]
        native, values = {}, {}
        for coordinate, value in native_facts:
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
                    or (kind=="behavior" and fact["document"] != document_path(native_input["component"],kind,subjects[coordinate]))):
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
            title, fields, body = split_frontmatter(raw)
            if dict(fields) != {"type":"spec", "spec-type":kind, "basis":"generated",
                                "component":native_input["component"], "version":native_input["version"]}:
                raise ProjectionError("projection spec classification differs")
            owned = {fact["anchor"] for fact in per_document[name]}
            present=set(anchors)-owned-{"metadata"}
            if (not owned<=set(anchors) or not present<=context_specs.keys()
                    or len(ast["blocks"])!=len(owned)+len(present)+2):
                raise ProjectionError("actual GFM anchors differ from independent fact and context coverage")
            if title.keys()!={"title"}:raise ProjectionError("unowned projection title metadata")
            if contexts:
                titles=None
                for fact in per_document[name]:
                    subject=subjects[tuple(fact["coordinate"])]
                    allowed=set(contexts[subject,"heading"]["titles"])
                    titles=allowed if titles is None else titles&allowed
                if title["title"] not in titles:
                    raise ProjectionError("projection title differs from its native subjects")
            document_subjects={subjects[tuple(fact["coordinate"])] for fact in per_document[name]}
            for target in present:
                if context_subjects[target] not in document_subjects:
                    raise ProjectionError("reading context has no native facts in its document")
                if target in context_owners:raise ProjectionError("duplicate reading context ownership")
                context_owners[target]=name
                context_blocks.append((target,ast["blocks"][anchors[target]]))
            if contexts:
                fact_subjects={fact["anchor"]:subjects[tuple(fact["coordinate"])] for fact in per_document[name]}
                active=None;section_facts=0
                for target in sorted(anchors,key=anchors.get):
                    if target in present and context_specs[target]["kind"]=="heading":
                        if active is not None and not section_facts:
                            raise ProjectionError("reading section has no native facts")
                        active=context_subjects[target];section_facts=0
                    elif target in owned and active is not None:
                        if fact_subjects[target]!=active:raise ProjectionError("reading section misstates its native fact scope")
                        section_facts+=1
                    elif target in present and active is not None and context_subjects[target]!=active:
                        raise ProjectionError("reading navigation misstates its native section scope")
                if active is not None and not section_facts:raise ProjectionError("reading section has no native facts")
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
                verify_semantics(kind, coordinate, values[coordinate], block, roles)
            metadata_prefix = '<a name="metadata"></a>\n\n'
            if not body.startswith(metadata_prefix):
                raise ProjectionError("unsupported projection source framing")
            body = body[len(metadata_prefix):]
            passages, cursor = {}, 0
            pattern = re.compile(r'<a name="((?:contract|context)-[0-9a-f]{64})"></a>\n\n([^\n]+)\n(?:\n|$)')
            for match in pattern.finditer(body):
                if match.start() != cursor or match[1] in passages:
                    raise ProjectionError("ambiguous projection source passage")
                cursor = match.end()
                passages[match[1]] = digest((match[2] + "\n").encode("utf-8"))
            if cursor != len(body) or passages.keys() != owned|present:
                raise ProjectionError("unowned or malformed projection source passage")
            if any(passages[f["anchor"]] != f["passage_sha256"] for f in per_document[name]):
                raise ProjectionError("projection passage differs from the recorded bytes")
        for target,block in context_blocks:
            spec=context_specs[target];links=[]
            if spec["kind"]=="navigation":
                for subject,label in spec["targets"]:
                    destination=context_anchor(native_input["component"],kind,subject,"heading")
                    if destination not in context_owners:
                        raise ProjectionError("reading navigation lost its native section target")
                    links.append((" ".join(label.split()),Path(context_owners[destination]).name+"#"+destination))
            verify_reading_context(block,spec,links)
        return {"qualification_scope":kind + "-readable-projection", "native_facts":len(native),
                "documents":len(ledger["files"]), "input_sha256":ledger["input_sha256"],
                "ledger_sha256":digest(ledger_path.read_bytes())}
    except ProjectionError:
        raise
    except (ValueError, TypeError, KeyError, OSError, UnicodeError) as exc:
        raise ProjectionError("unsupported or invalid readable projection") from exc
