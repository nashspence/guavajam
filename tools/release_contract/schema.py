"""Typed native schema readout, normative projection and conservative directional diff."""
from a_guavajam_native_contract_gfm_renderer.schema_profile import (
    PROFILE, DIALECT, COORDINATE_POLICY, Graph, MAPS, ARRAYS, SINGLES,
    PRESENTATION, AUDIT, literal, pointer)
from a_guavajam_native_contract_gfm_renderer.common import canonical, digest

PROJECTION_PROFILE = "guavajam.json-schema.normative.v1"


def read_resources(resources, root, *, format_policy="annotation"):
    """Retain exact JSON resource text; no source imports or network resolution."""
    record = {"profile":PROFILE, "dialect":DIALECT, "root":root,
              "format_policy":format_policy, "coordinate_policy":COORDINATE_POLICY,
              "resources":dict(resources)}
    Graph(record)
    return record


def reader_facts(record):
    """Enumerate native positions before a renderer selects readable passages."""
    yield from _reader_facts(Graph(record))


def _reader_facts(graph):
    record = graph.record
    for name in ("dialect", "root", "format_policy", "coordinate_policy"):
        yield ("json-schema", "profile", record["root"], name), record[name]
    for (uri, location), node in sorted(graph.nodes.items()):
        identity = ("json-schema", uri, location)
        yield (*identity, "schema"), {"kind":"boolean", "value":node} if type(node) is bool else {"kind":"object"}
        if type(node) is bool:
            continue
        for key, value in sorted(node.items()):
            if key in AUDIT:
                continue
            if key in MAPS:
                payload = {"kind":"named-schemas", "members":sorted(value)}
            elif key in ARRAYS:
                payload = {"kind":"ordered-schemas", "count":len(value)}
            elif key in SINGLES:
                payload = {"kind":"subschema"}
            elif key == "$ref":
                payload = {"kind":"reference", "spelling":value,
                           "target":list(graph.references[uri, location])}
            else:
                payload = literal(value)
            yield (*identity, key), payload


def normative(record):
    """Remove only deliberately classified schema annotations, never data keys."""
    return _normative(Graph(record))


def _normative(graph):
    record = graph.record
    def visit(uri, location):
        node = graph.nodes[uri, location]
        if type(node) is bool:
            return {"boolean-schema":node}
        result = {}
        for key, value in sorted(node.items()):
            if key in PRESENTATION | AUDIT:
                continue
            if key in MAPS:
                result[key] = {name:visit(uri, pointer(pointer(location, key), name)) for name in sorted(value)}
            elif key in ARRAYS:
                result[key] = [visit(uri, pointer(pointer(location, key), i)) for i in range(len(value))]
            elif key in SINGLES:
                result[key] = visit(uri, pointer(location, key))
            else:
                result[key] = literal(value)
        return {"object-schema":result}
    return {"projection":PROJECTION_PROFILE} | {key:record[key] for key in ("profile", "dialect", "root", "format_policy", "coordinate_policy")} | {
        "resources":{uri:visit(uri, "") for uri in sorted(graph.roots)}}


def digests(record):
    return _digests(Graph(record))


def _digests(graph):
    record = graph.record
    audit = [{"resource":uri, "pointer":location, "keyword":key, "value":literal(node[key])}
             for (uri, location), node in sorted(graph.nodes.items()) if type(node) is dict
             for key in sorted(AUDIT & node.keys())]
    return {"normative":digest(canonical(_normative(graph))),
            "native_payload":digest(canonical(record)), "audit":digest(canonical(audit))}


def compare(previous, current, *, direction):
    """Classify only monotone root bounds; unfamiliar changes require review."""
    if direction not in {"accepted-input", "emitted-output"}:
        raise ValueError("schema comparison requires an explicit direction")
    return _compare(Graph(previous), Graph(current), direction=direction)


def _compare(old, new, *, direction):
    previous, current = old.record, new.record
    before, after = _digests(old), _digests(new)
    if before["normative"] == after["normative"]:
        return {"status":"unchanged", "direction":direction, "before":before, "after":after, "changes":[]}
    left = {key:value for key,value in _reader_facts(old)
            if key[-1] not in PRESENTATION}
    right = {key:value for key,value in _reader_facts(new)
             if key[-1] not in PRESENTATION}
    changes = []
    for coordinate in sorted(left.keys() | right.keys()):
        if left.get(coordinate) == right.get(coordinate):
            continue
        effect, status = "unclassified", "review-required"
        # Keep the first comparison profile deliberately conservative: do not
        # infer polarity through references, conditions or composition.
        if (len(coordinate) == 4 and coordinate[2] == ""
                and coordinate[1] == previous["root"] == current["root"]
                and type(old.nodes[coordinate[1], ""]) is dict
                and type(new.nodes[coordinate[1], ""]) is dict
                and old.nodes.keys() == new.nodes.keys()
                and old.roots.keys() == new.roots.keys()
                and coordinate[-1] in {"minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum",
                    "minItems", "maxItems", "minLength", "maxLength", "minProperties", "maxProperties"}):
            key, uri = coordinate[-1], coordinate[1]
            a, b = old.nodes[uri, ""].get(key), new.nodes[uri, ""].get(key)
            if a is not None and b is not None:
                wider = b > a if key.startswith("max") or key == "exclusiveMaximum" else b < a
                effect = "constraint-widened" if wider else "constraint-narrowed"
                compatible = wider if direction == "accepted-input" else not wider
                status = "compatible" if compatible else "breaking"
        changes.append({"coordinate":list(coordinate), "effect":effect, "status":status,
                        "before":left.get(coordinate), "after":right.get(coordinate)})
    status = ("review-required" if any(c["status"] == "review-required" for c in changes) else
              "breaking" if any(c["status"] == "breaking" for c in changes) else "compatible")
    return {"status":status, "direction":direction, "before":before, "after":after, "changes":changes}


def reader_subjects(record):
    return _reader_subjects(Graph(record))


def _reader_subjects(graph):
    return {coordinate:(("profile",graph.record["root"]) if coordinate[1] == "profile" else
                        ("resource",coordinate[1],"pointer",coordinate[2]))
            for coordinate,_ in _reader_facts(graph)}


def reader_links(record):
    return _reader_links(Graph(record))


def _reader_links(graph):
    record=graph.record
    result = {("json-schema","profile",record["root"],"root"):[("json-schema",record["root"],"","schema")]}
    for (uri, location),node in graph.nodes.items():
        if type(node) is not dict:
            continue
        for key,value in node.items():
            coordinate = ("json-schema",uri,location,key)
            if key == "$ref":
                target_uri,target = graph.references[uri,location]
                result[coordinate] = [("json-schema",target_uri,target,"schema")]
            elif key in MAPS:
                result[coordinate] = [("json-schema",uri,pointer(pointer(location,key),name),"schema") for name in sorted(value)]
            elif key in ARRAYS:
                result[coordinate] = [("json-schema",uri,pointer(pointer(location,key),i),"schema") for i in range(len(value))]
            elif key in SINGLES:
                result[coordinate] = [("json-schema",uri,pointer(location,key),"schema")]
    return result


def reader_contexts(record):
    """Enumerate native section scopes and parent/resource relationships."""
    return _reader_contexts(Graph(record))


def _reader_contexts(graph):
    record=graph.record
    profile=("profile",record["root"])
    contexts={
        (profile,"heading"):{"kind":"heading","level":2,"text":"Schema profile",
                               "titles":["JSON Schema profile — "+record["root"]]},
        (profile,"navigation"):{"kind":"navigation","targets":[
            (("resource",uri,"pointer",""),uri) for uri in sorted(graph.roots)]}}
    parents={}
    for (uri,location),node in graph.nodes.items():
        if type(node) is dict:
            for key in node.keys() & (MAPS|ARRAYS|SINGLES):
                for child in graph.children(uri,location,key):parents[child]=(uri,location)
    for uri,location in graph.nodes:
        subject=("resource",uri,"pointer",location)
        titles=[uri+" — root schema"]
        prefix=""
        for token in location.split("/")[1:]:
            prefix+="/"+token
            if (uri,prefix) in graph.nodes:titles.append(uri+" — "+prefix)
        contexts[subject,"heading"]={"kind":"heading","level":2,
            "text":"Schema at "+location if location else "Root schema","titles":titles}
        if (uri,location) in parents:
            parent_uri,parent=parents[uri,location]
            targets=[(("resource",parent_uri,"pointer",parent),parent if parent else parent_uri+" — root schema")]
        else:targets=[(profile,"Schema profile")]
        contexts[subject,"navigation"]={"kind":"navigation","targets":targets}
    return contexts
