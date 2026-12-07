"""Readable schema semantics and links to pinned subschemas, without expansion."""
from decimal import Decimal
import json
from pathlib import PurePosixPath

from .common import RenderError, Fact, code, plain, document, document_path, anchor, _Context, _navigation
from .schema_profile import Graph, MAPS, ARRAYS, SINGLES, AUDIT, literal


def literal_text(value):
    """Literal JSON belongs inline in its explanatory paragraph, never in an appendix."""
    def encode(item):
        encoded = literal(item)
        kind = encoded["kind"]
        if kind == "null":
            return "null"
        if kind == "boolean":
            return "true" if item else "false"
        if kind == "number":
            coefficient, exponent = encoded["coefficient"], encoded["exponent"]
            return (format(Decimal(coefficient + "e" + str(exponent)), "f")
                    if -6 <= exponent <= 6 else coefficient + "e" + str(exponent))
        if kind == "text":
            return json.dumps(item, ensure_ascii=False)
        if kind == "array":
            return "[" + ", ".join(encode(v) for v in item) + "]"
        if kind == "object":
            return "{" + ", ".join(json.dumps(k, ensure_ascii=False) + ": " + encode(v)
                                   for k,v in sorted(item.items())) + "}"
        raise RenderError("unsupported native JSON literal")
    return code(encode(value))


def subject(uri, location):
    return ("resource", uri, "pointer", location)


def _node_heading(location):
    return "Root schema" if not location else "Schema at "+location


def render_schema(record, component, version):
    graph = Graph(record)
    files, ledger = {}, []
    owners,parents,groups={},{},{}
    def collect(uri,location,owner):
        owners[uri,location]=owner
        groups.setdefault((uri,owner),[]).append((uri,location))
        node=graph.nodes[uri,location]
        if type(node) is dict:
            for key in sorted(node.keys() & (MAPS|ARRAYS|SINGLES)):
                for child_uri,child_location in graph.children(uri,location,key):
                    parents[child_uri,child_location]=(uri,location)
                    collect(child_uri,child_location,child_location if key=="$defs" else owner)
    for uri in sorted(graph.roots):collect(uri,"","")

    def navigation(identity,targets):
        return _navigation(component,"json-schema",identity,targets)

    def link(uri, location, label):
        path = document_path(component, "json-schema", subject(uri, owners[uri,location]))
        target = anchor(component, ("json-schema", uri, location, "schema"))
        return "[" + plain(label) + "](" + PurePosixPath(path).name + "#" + target + ")"

    def emit(identity, title, facts):
        path, raw, entries = document(component, version, "json-schema", identity, title, facts)
        if path in files:
            raise RenderError("duplicate schema document subject")
        files[path] = raw
        ledger.extend(entries)

    profile_text = {
        "dialect":"**Schema dialect.** Interpret schema keywords under " + code(record["dialect"]) + ".",
        "root":"**Entry schema.** Begin validation at " + link(record["root"], "", record["root"]) + ".",
        "format_policy":"**Format policy.** Format names are annotations; this profile does not assert their validity.",
        "coordinate_policy":"**Citation coordinates.** Schema locations use JSON Pointers. Anonymous array positions are positional; reordering those positions can change citation identities.",
    }
    profile=("profile",record["root"])
    emit(profile,"JSON Schema profile — "+record["root"],[
        _Context(profile,"heading","## Schema profile"),
        *navigation(profile,[(subject(uri,""),subject(uri,""),uri) for uri in sorted(graph.roots)]),
        *(Fact(("json-schema","profile",record["root"],key),record[key],text) for key,text in profile_text.items())])

    blocks={identity:[] for identity in groups}
    for uri,location in (item for group in groups.values() for item in group):
        node=graph.nodes[uri,location]
        identity = ("json-schema", uri, location)
        if type(node) is bool:
            value = {"kind":"boolean", "value":node}
            meaning = ("This Boolean schema permits every JSON instance." if node else
                       "No JSON instance satisfies this Boolean schema.")
        else:
            value = {"kind":"object"}
            meaning = "This object declares schema keywords; every applicable assertion must hold, including constraints reached through references."
        facts = [Fact((*identity,"schema"),value,"**Schema form.** " + meaning)]
        if type(node) is dict:
            for key,value in sorted(node.items()):
                if key in AUDIT:
                    continue
                if key in MAPS | ARRAYS | SINGLES:
                    children = graph.children(uri,location,key)
                    if key in MAPS:
                        payload = {"kind":"named-schemas","members":sorted(value)}
                        labels = sorted(value)
                    elif key in ARRAYS:
                        payload = {"kind":"ordered-schemas","count":len(value)}
                        labels = ["position " + str(i) for i in range(len(value))]
                    else:
                        payload, labels = {"kind":"subschema"}, [key]
                    links = "; ".join(link(child_uri,child_pointer,label)
                        for (child_uri,child_pointer),label in zip(children,labels))
                    meanings = {
                        "$defs":"Reusable named schemas are declared here; their presence alone does not apply them to an instance.",
                        "properties":"Apply each named schema when the corresponding object property is present.",
                        "patternProperties":"Apply each schema to object properties whose names match its regular expression.",
                        "dependentSchemas":"When a named object property is present, apply its schema to the entire object.",
                        "allOf":"Every listed subschema must match.",
                        "anyOf":"At least one listed subschema must match.",
                        "oneOf":"Exactly one listed subschema must match.",
                        "prefixItems":"Apply the ordered subschemas to the corresponding array positions, starting at zero.",
                        "items":"Apply this subschema to array items after the declared prefixItems positions.",
                        "contains":"Test array members against this schema; contains, minContains and maxContains determine the required matching count.",
                        "additionalProperties":"Apply this schema to object properties not named by this object's properties or matched by its patternProperties.",
                        "propertyNames":"Apply this schema to each object property's name as text.",
                        "not":"Reject an instance that satisfies this subschema.",
                        "if":"This condition selects the then or else branch; the condition does not itself require the instance to match.",
                        "then":"When this object's if schema matches, apply this subschema; without if this keyword has no effect.",
                        "else":"When this object's if schema does not match, apply this subschema; without if this keyword has no effect.",
                        "unevaluatedItems":"Apply this schema to array items not already evaluated under the dialect's evaluation rules.",
                        "unevaluatedProperties":"Apply this schema to object properties not already evaluated under the dialect's evaluation rules.",
                        "contentSchema":"This annotation describes decoded string content; it does not itself require decoding or validation of that content.",
                    }
                    text = "**" + plain(key) + ".** " + meanings[key] + (" Subschemas: " + links + "." if links else " No subschemas are declared.")
                elif key == "$ref":
                    target = graph.references[uri,location]
                    payload = {"kind":"reference","spelling":value,"target":list(target)}
                    text = ("**Referenced schema.** Apply " + link(*target, value) +
                            "; sibling keywords still apply. The target comes only from the pinned resource graph.")
                else:
                    payload = literal(value)
                    text = keyword_text(key,value)
                facts.append(Fact((*identity,key),payload,text))
        section=subject(uri,location)
        if (uri,location) in parents:
            parent_uri,parent_location=parents[uri,location]
            related=[(subject(parent_uri,parent_location),subject(parent_uri,owners[parent_uri,parent_location]),
                      parent_location if parent_location else parent_uri+" — root schema")]
        else:
            related=[(profile,profile,"Schema profile")]
        blocks[uri,owners[uri,location]].extend([
            _Context(section,"heading","## "+plain(_node_heading(location))),
            *navigation(section,related),*facts])
    for (uri,location),facts in blocks.items():
        title=uri+(" — "+location if location else " — root schema")
        emit(subject(uri,location),title,facts)
    return files, ledger


def keyword_text(key, value):
    native = literal_text(value)
    meanings = {
        "$schema":"The declared dialect identity is ",
        "$id":"The static identity of this resource is ",
        "title":"The presentation title annotation is ",
        "description":"The presentation description annotation is ",
        "type":"A valid instance has one of the declared JSON types ",
        "const":"A valid instance equals the literal value ",
        "enum":"A valid instance equals at least one literal in this array; an empty array permits no instances: ",
        "default":"The suggested default annotation is shown below; runtime insertion is not implied: ",
        "examples":"These literal examples annotate the schema without asserting validity or inserting values: ",
        "required":"For an object, each property in this array must be present: ",
        "dependentRequired":"When a listed object property is present, the names in its corresponding array are also required: ",
        "format":"This format name is an annotation under the declared format policy, not an assertion: ",
        "pattern":"For a string, this ECMA-262 regular expression must find a match; matching is not implicitly anchored: ",
        "minimum":"A numeric instance must be greater than or equal to ",
        "maximum":"A numeric instance must be less than or equal to ",
        "exclusiveMinimum":"A numeric instance must be strictly greater than ",
        "exclusiveMaximum":"A numeric instance must be strictly less than ",
        "multipleOf":"A numeric instance must be an integer multiple of ",
        "uniqueItems":"For arrays, require pairwise distinct items when this flag is true: ",
        "deprecated":"This annotation marks the described use as deprecated when true: ",
        "readOnly":"This annotation identifies data intended for reading rather than writing when true: ",
        "writeOnly":"This annotation identifies data intended for writing rather than reading when true: ",
        "contentEncoding":"This annotation names the string content encoding; automatic decoding is not implied: ",
        "contentMediaType":"This annotation names the decoded content media type; automatic validation is not implied: ",
    }
    bounds = {
        "minLength":("string characters","at least"),"maxLength":("string characters","at most"),
        "minItems":("array items","at least"),"maxItems":("array items","at most"),
        "minProperties":("object properties","at least"),"maxProperties":("object properties","at most"),
        "minContains":("array members matching contains","at least"),
        "maxContains":("array members matching contains","at most"),
    }
    if key in bounds:
        unit, operator = bounds[key]
        text = "For the applicable instance type, the number of " + unit + " is " + operator + " "
        if key in {"minContains","maxContains"}:
            text = "When contains is declared, the number of matching array members is " + operator + " "
    elif key in meanings:
        text = meanings[key]
    else:
        raise RenderError("no readable semantics for this supported schema keyword")
    return "**" + plain(key) + ".** " + text + native + "."
