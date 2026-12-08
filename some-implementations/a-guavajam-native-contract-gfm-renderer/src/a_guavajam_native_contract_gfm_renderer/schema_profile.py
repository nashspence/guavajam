"""Finite inert Draft 2020-12 resource graph; no retrieval or instance validation."""
from decimal import Decimal
import json
import re
from urllib.parse import urldefrag, urlsplit

from .common import RenderError, MAX_DEPTH, MAX_INPUT_BYTES, exact_fields

PROFILE = "guavajam.json-schema.v1"
DIALECT = "https://json-schema.org/draft/2020-12/schema"
COORDINATE_POLICY = "json-pointer-with-positional-anonymous-arrays"
MAX_NODES = 10_000
MAX_RESOURCE_BYTES = 8 * 1024 * 1024
MAX_RESOURCES = 256

# Only these positions contain schemas. Literal application data never enters
# this traversal, even when it contains a key with one of these spellings.
MAPS = frozenset({"$defs", "properties", "patternProperties", "dependentSchemas"})
ARRAYS = frozenset({"allOf", "anyOf", "oneOf", "prefixItems"})
SINGLES = frozenset({"not", "if", "then", "else", "items", "contains",
    "additionalProperties", "propertyNames", "unevaluatedItems",
    "unevaluatedProperties", "contentSchema"})
TEXT = frozenset({"$schema", "$id", "$ref", "$comment", "title", "description",
    "format", "pattern", "contentEncoding", "contentMediaType"})
COUNTS = frozenset({"minItems", "maxItems", "minContains", "maxContains",
    "minLength", "maxLength", "minProperties", "maxProperties"})
NUMBERS = frozenset({"minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum", "multipleOf"})
FLAGS = frozenset({"uniqueItems", "deprecated", "readOnly", "writeOnly"})
LITERALS = frozenset({"default", "const", "enum", "examples"})
KEYWORDS = MAPS | ARRAYS | SINGLES | TEXT | COUNTS | NUMBERS | FLAGS | LITERALS | {
    "type", "required", "dependentRequired"}
PRESENTATION = frozenset({"title", "description"})
AUDIT = frozenset({"$comment"})
TYPES = frozenset({"null", "boolean", "integer", "number", "string", "array", "object"})


def pointer(parent, token):
    return parent + "/" + str(token).replace("~", "~0").replace("/", "~1")


def number(value):
    """JSON numeric value, without binary rounding or spelling-based inequality."""
    if type(value) not in {int, Decimal}:
        raise RenderError("schema numbers require exact JSON integers or decimals")
    value = Decimal(value)
    if not value.is_finite():
        raise RenderError("non-finite schema number")
    sign, digits, exponent = value.as_tuple()
    coefficient = "".join(map(str, digits)).lstrip("0")
    if not coefficient:
        coefficient, exponent = "0", 0
    else:
        reduced = coefficient.rstrip("0")
        exponent += len(coefficient) - len(reduced)
        coefficient = ("-" if sign else "") + reduced
    if len(coefficient) > 4096 or abs(exponent) > 100_000:
        raise RenderError("schema number exceeds the exact numeric profile")
    return {"kind":"number", "coefficient":coefficient, "exponent":exponent}


def literal(value, depth=0):
    if depth > MAX_DEPTH:
        raise RenderError("schema literal exceeds the finite depth profile")
    if value is None:
        return {"kind":"null"}
    if type(value) is bool:
        return {"kind":"boolean", "value":value}
    if type(value) is str:
        value.encode("utf-8")
        return {"kind":"text", "value":value}
    if type(value) in {int, Decimal}:
        return number(value)
    if type(value) is list:
        return {"kind":"array", "items":[literal(item, depth + 1) for item in value]}
    if type(value) is dict and all(type(key) is str for key in value):
        return {"kind":"object", "members":{key:literal(value[key], depth + 1) for key in sorted(value)}}
    raise RenderError("unsupported schema literal; parse fractional JSON numbers exactly")


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise RenderError("duplicate native schema JSON member")
        result[key] = value
    return result


def parse(raw):
    if type(raw) is not str or len(raw.encode("utf-8")) > MAX_RESOURCE_BYTES:
        raise RenderError("native schema resource exceeds its finite byte profile")
    try:
        return json.loads(raw, object_pairs_hook=unique, parse_float=Decimal,
            parse_constant=lambda _: (_ for _ in ()).throw(RenderError("non-finite schema JSON")))
    except (ValueError, RecursionError) as exc:
        raise RenderError("invalid native schema JSON") from exc


def resource_id(value):
    if type(value) is not str or not value or len(value) > 2048 or not value.isascii():
        raise RenderError("schema resource requires a bounded absolute identity")
    uri = urlsplit(value)
    if uri.fragment or uri.query or "#" in value or "%" in value:
        raise RenderError("schema resource identity cannot contain a query, fragment or escape")
    if uri.scheme == "urn" and re.fullmatch(r"urn:[a-z][a-z0-9-]*:[a-zA-Z0-9:._-]+", value):
        return value
    if uri.scheme == "https" and uri.hostname and not uri.username and not uri.password:
        if uri.port in {None, 443} and "\\" not in value and not re.search(r"\s", value):
            return value
    raise RenderError("unsupported static schema resource identity")


def names(value):
    if (type(value) is not list or any(type(v) is not str for v in value)
            or len(set(value)) != len(value)):
        raise RenderError("schema names must be a unique text array")


class Graph:
    """Resolve only supplied static roots and actual schema-valued pointers."""
    def __init__(self, record):
        exact_fields(record, {"profile", "dialect", "root", "format_policy",
                              "coordinate_policy", "resources"})
        if (record["profile"] != PROFILE or record["dialect"] != DIALECT
                or record["format_policy"] != "annotation"
                or record["coordinate_policy"] != COORDINATE_POLICY):
            raise RenderError("unsupported native schema profile or policy")
        resources = record["resources"]
        if (type(resources) is not dict or not resources or len(resources) > MAX_RESOURCES
                or record["root"] not in resources
                or any(type(v) is not str for v in resources.values())
                or sum(len(v.encode("utf-8")) for v in resources.values()) > MAX_INPUT_BYTES):
            raise RenderError("invalid pinned schema resource inventory")
        self.record, self.roots, self.nodes, self.references = record, {}, {}, {}
        for uri, raw in sorted(resources.items()):
            resource_id(uri)
            self.roots[uri] = parse(raw)
            self._collect(uri, "", self.roots[uri], 0)
        for (uri, location), node in self.nodes.items():
            if type(node) is dict and "$ref" in node:
                self.references[uri, location] = self.resolve(uri, node["$ref"])

    def _collect(self, uri, location, node, depth):
        if depth > MAX_DEPTH or len(self.nodes) >= MAX_NODES:
            raise RenderError("native schema graph exceeds its finite profile")
        self.nodes[uri, location] = node
        if type(node) is bool:
            return
        if type(node) is not dict or node.keys() - KEYWORDS:
            raise RenderError("unsupported schema keyword or schema-valued shape")
        for key, value in node.items():
            if key in TEXT:
                if type(value) is not str:
                    raise RenderError("schema text keyword requires text")
                value.encode("utf-8")
            if key in {"$schema", "$id"} and location:
                raise RenderError("nested schema dialects and identities exceed the static profile")
            if key == "$schema" and value != DIALECT or key == "$id" and value != uri:
                raise RenderError("schema dialect or root identity differs from the pinned graph")
            if key in COUNTS:
                number(value)
                if value < 0 or type(value) is Decimal and value != value.to_integral_value():
                    raise RenderError("schema count requires a nonnegative integer")
            if key in NUMBERS:
                number(value)
                if key == "multipleOf" and value <= 0:
                    raise RenderError("schema divisor must be positive")
            if key in FLAGS and type(value) is not bool:
                raise RenderError("schema flag requires a boolean")
            if key == "type":
                choices = value if type(value) is list else [value]
                names(choices)
                if not choices or any(item not in TYPES for item in choices):
                    raise RenderError("unsupported schema instance type")
            if key == "required":
                names(value)
            if key == "dependentRequired":
                if type(value) is not dict or any(type(k) is not str for k in value):
                    raise RenderError("invalid dependent required-property map")
                for child in value.values():
                    names(child)
            if key in LITERALS:
                if key in {"enum", "examples"} and type(value) is not list:
                    raise RenderError("schema enum and examples require arrays")
                literal(value)
            if key in MAPS:
                if type(value) is not dict or any(type(k) is not str for k in value):
                    raise RenderError("invalid named subschema map")
                for name, child in value.items():
                    self._collect(uri, pointer(pointer(location, key), name), child, depth + 1)
            if key in ARRAYS:
                if type(value) is not list or not value:
                    raise RenderError("invalid ordered subschema array")
                for index, child in enumerate(value):
                    self._collect(uri, pointer(pointer(location, key), index), child, depth + 1)
            if key in SINGLES:
                self._collect(uri, pointer(location, key), value, depth + 1)

    def resolve(self, uri, reference):
        if type(reference) is not str or "%" in reference:
            raise RenderError("unsupported schema reference spelling")
        if reference.startswith("#"):
            target_uri, target = uri, reference[1:]
        else:
            target_uri, target = urldefrag(reference)
            resource_id(target_uri)
        if (target_uri, target) not in self.nodes:
            raise RenderError("reference must resolve to a supplied schema-valued pointer")
        return target_uri, target

    def children(self, uri, location, keyword):
        value = self.nodes[uri, location][keyword]
        if keyword in MAPS:
            return [(uri, pointer(pointer(location, keyword), key)) for key in sorted(value)]
        if keyword in ARRAYS:
            return [(uri, pointer(pointer(location, keyword), i)) for i in range(len(value))]
        if keyword in SINGLES:
            return [(uri, pointer(location, keyword))]
        raise RenderError("keyword is not a schema relationship")
