"""Bounded inert values, stable native coordinates and ordinary GFM output custody."""
from dataclasses import dataclass
import hashlib
import json
import re

from guavajam.supporting_gfm import MAX_RECORD_BYTES
from guavajam.supporting_metadata import document_frontmatter

INPUT_SCHEMA = "guavajam.contract-render-input.v1"
LEDGER_SCHEMA = "guavajam.contract-gfm.v1"
ENCODING = "guavajam.contract-json.v1"
MAX_INPUT_BYTES = 16 * 1024 * 1024
MAX_LEDGER_BYTES = 16 * 1024 * 1024
MAX_DEPTH = 64


class RenderError(ValueError):
    pass


def canonical(value):
    """Profile: UTF-8, sorted string keys, exact integers, no floating JSON numbers."""
    def check(item, depth=0):
        if depth > MAX_DEPTH:
            raise RenderError("inert record nesting exceeds the supported profile")
        if item is None or type(item) in {str, bool, int}:
            return
        if type(item) is list:
            for child in item:
                check(child, depth + 1)
            return
        if type(item) is dict and all(type(key) is str for key in item):
            for child in item.values():
                check(child, depth + 1)
            return
        raise RenderError("unsupported inert JSON value")
    check(value)
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False,
                       separators=(",", ":")) + "\n").encode("utf-8")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def exact_fields(value, fields):
    if type(value) is not dict or value.keys() != set(fields):
        raise RenderError("unsupported or missing native record fields")


def plain(value):
    if not isinstance(value, str):
        raise RenderError("expected native text")
    # Preserve text, without allowing supplied Markdown or HTML to become structure.
    return re.sub(r"([\\*_{}\[\]<>#!|" + chr(96) + r"])", r"\\\1", value).replace("\n", " ")


def code(value):
    if not isinstance(value, str) or "\n" in value or "\r" in value:
        raise RenderError("inline literal must be one line")
    tick = chr(96)
    length = max((len(v) for v in re.findall(tick + "+", value)), default=0) + 1
    pad = " " if value.startswith(tick) or value.endswith(tick) or value.startswith(" ") or value.endswith(" ") else ""
    return tick * length + pad + value + pad + tick * length


def anchor(component, coordinate):
    return "contract-" + digest(canonical({"component": component, "coordinate": list(coordinate)}))


@dataclass(frozen=True)
class Fact:
    coordinate: tuple[str, ...]
    value: object
    text: str


def document_path(component, kind, subject):
    identity = {"component": component, "kind": kind, "subject": list(subject)}
    return "content/supporting/spec-" + kind + "-" + digest(canonical(identity)) + ".md"


def document(component, version, kind, subject, title, facts):
    path = document_path(component, kind, subject)
    body, entries, seen = [], [], set()
    for fact in facts:
        target = anchor(component, fact.coordinate)
        if target in seen or not fact.text.strip():
            raise RenderError("duplicate or empty generated semantic passage")
        seen.add(target)
        statement = fact.text.rstrip() + "\n"
        body.append('<a name="' + target + '"></a>\n\n' + statement + "\n")
        entries.append({"coordinate": list(fact.coordinate), "document": path,
                        "anchor": target, "native_sha256": digest(canonical(fact.value)),
                        "passage_sha256": digest(statement.encode("utf-8"))})
    source = (document_frontmatter(title, metadata=[
        ("type", "spec"), ("spec-type", kind), ("component", component),
        ("version", version), ("basis", "generated")])
        + '<a name="metadata"></a>\n\n' + "".join(body)).rstrip("\n").encode("utf-8") + b"\n"
    if len(source) > MAX_RECORD_BYTES:
        raise RenderError("native subject exceeds the document profile; no truncation is permitted")
    return path, source, entries
