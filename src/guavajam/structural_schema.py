"""Finite structural JSON Schema validation for package-owned declarations.

This runtime profile is deliberately smaller than the developer schema reader.
No retrieval, dynamic scope, custom vocabulary or format assertion is supported.
"""
import math
import re

DIALECT = "https://json-schema.org/draft/2020-12/schema"
KEYWORDS = {"$schema", "$id", "$defs", "$ref", "title", "description", "format",
            "type", "const", "properties", "required", "additionalProperties", "items",
            "maxItems", "minItems", "minLength", "maxLength", "pattern", "enum", "default", "writeOnly"}
TYPES = {"object", "array", "string", "boolean", "null", "integer", "number"}
MAX_NODES = 10_000
MAX_DEPTH = 64


class StructureError(ValueError):
    pass


class SchemaProfileError(ValueError):
    pass


def pointer(parent, token):
    return parent + "/" + token.replace("~", "~0").replace("/", "~1")


class StructuralValidator:
    """Compile one static local resource, then validate without modifying data."""
    def __init__(self, schema, *, format_policy="annotation"):
        if format_policy != "annotation":
            raise SchemaProfileError("the structural profile treats format as annotation only")
        self.format_policy = format_policy
        self.schema = schema
        self.nodes = {}
        self.patterns = {}
        self._collect(schema, "", 0)
        for node in self.nodes.values():
            if isinstance(node, dict) and "$ref" in node:
                self._target(node["$ref"])
        self._acyclic("", set(), set())

    def _collect(self, node, location, depth):
        if depth > MAX_DEPTH or len(self.nodes) >= MAX_NODES:
            raise SchemaProfileError("owned structural schema exceeds its finite profile")
        self.nodes[location] = node
        if type(node) is bool:
            return
        if type(node) is not dict or node.keys() - KEYWORDS:
            raise SchemaProfileError("unsupported structural schema keyword or shape")
        if "$schema" in node and (location or node["$schema"] != DIALECT):
            raise SchemaProfileError("unsupported structural schema dialect")
        if "$id" in node and (location or type(node["$id"]) is not str
                              or re.fullmatch(r"urn:[a-z][a-z0-9-]*:[a-z0-9][a-z0-9:._-]*", node["$id"]) is None):
            raise SchemaProfileError("structural schema requires one static root URN")
        for name in ("title", "description", "format"):
            if name in node and type(node[name]) is not str:
                raise SchemaProfileError("schema annotation requires text")
        if "type" in node and (type(node["type"]) is not str or node["type"] not in TYPES):
            raise SchemaProfileError("unsupported structural type")
        if "const" in node and node["const"] is not None and type(node["const"]) not in {str, bool, int}:
            raise SchemaProfileError("structural const profile permits scalar non-floating literals only")
        if "default" in node and node["default"] is not None and type(node["default"]) not in {str,bool,int}:
            raise SchemaProfileError("structural defaults permit scalar non-floating literals only")
        if "writeOnly" in node and type(node["writeOnly"]) is not bool:
            raise SchemaProfileError("writeOnly annotation requires a boolean")
        if "enum" in node and (type(node["enum"]) is not list or len(node["enum"])>128
                or any(value is not None and type(value) not in {str,bool,int} for value in node["enum"])):
            raise SchemaProfileError("structural enum requires bounded scalar non-floating literals")
        if "required" in node and (type(node["required"]) is not list
                or any(type(v) is not str for v in node["required"])
                or len(set(node["required"])) != len(node["required"])):
            raise SchemaProfileError("invalid required-property declaration")
        for name in ("maxItems", "minItems", "minLength", "maxLength"):
            if name in node and (type(node[name]) is not int or node[name] < 0):
                raise SchemaProfileError("invalid structural bound")
        if "pattern" in node:
            pattern = node["pattern"]
            # Finite common syntax: ASCII literals/classes and fixed repetition.
            # This avoids interpreting Python-only regex syntax as an ECMA promise.
            middle = pattern.removeprefix("^").removesuffix("$") if type(pattern) is str else ""
            if not middle or not re.fullmatch(r"(?:\[[a-zA-Z0-9-]+\](?:\{[1-9][0-9]*\})?|[a-zA-Z0-9_-])+", middle):
                raise SchemaProfileError("unsupported structural regex syntax")
            try:
                self.patterns[location] = re.compile(pattern)
            except re.error as exc:
                raise SchemaProfileError("invalid structural regex") from exc
        for name in ("$defs", "properties"):
            if name not in node:
                continue
            if type(node[name]) is not dict or any(type(v) is not str for v in node[name]):
                raise SchemaProfileError("invalid named schema collection")
            for key, child in node[name].items():
                self._collect(child, pointer(pointer(location, name), key), depth + 1)
        for name in ("items", "additionalProperties"):
            if name in node:
                self._collect(node[name], pointer(location, name), depth + 1)

    def _target(self, ref):
        if (type(ref) is not str or not ref.startswith("#") or "%" in ref
                or ref[1:] not in self.nodes):
            raise SchemaProfileError("structural reference must identify a local schema node")
        return ref[1:]

    def _acyclic(self, location, active, complete):
        if location in active:
            raise SchemaProfileError("cyclic references exceed the structural profile")
        if location in complete:
            return
        active.add(location)
        node = self.nodes[location]
        if type(node) is dict:
            if "$ref" in node:
                self._acyclic(self._target(node["$ref"]), active, complete)
            for key in ("$defs", "properties"):
                for name in node.get(key, {}):
                    self._acyclic(pointer(pointer(location, key), name), active, complete)
            for key in ("items", "additionalProperties"):
                if key in node:
                    self._acyclic(pointer(location, key), active, complete)
        active.remove(location)
        complete.add(location)

    def validate(self, value):
        self._validate(value, "", "", 0)
        return value

    def _validate(self, value, location, instance, depth):
        if depth > MAX_DEPTH:
            raise StructureError("instance exceeds the structural depth bound")
        node = self.nodes[location]
        def fail(message):
            raise StructureError((instance or "/") + ": " + message)
        if node is False:
            fail("this value is prohibited")
        if node is True:
            return
        if "$ref" in node:
            self._validate(value, self._target(node["$ref"]), instance, depth + 1)
        if "const" in node and (value != node["const"] or
                isinstance(value, bool) != isinstance(node["const"], bool)):
            fail("constant differs")
        if "enum" in node and not any(value==choice and isinstance(value,bool)==isinstance(choice,bool)
                                      for choice in node["enum"]):
            fail("value is outside the declared choices")
        kind = node.get("type")
        checks = {
            "object":isinstance(value, dict), "array":isinstance(value, list),
            "string":isinstance(value, str), "boolean":type(value) is bool, "null":value is None,
            "integer":type(value) is int or type(value) is float and math.isfinite(value) and value.is_integer(),
            "number":type(value) is int or type(value) is float and math.isfinite(value),
        }
        if kind and not checks[kind]:
            fail("expected " + kind)
        if isinstance(value, str):
            if len(value) < node.get("minLength", 0) or "maxLength" in node and len(value) > node["maxLength"]:
                fail("text length differs from its declared bounds")
            if location in self.patterns and self.patterns[location].search(value) is None:
                fail("text does not match the declared pattern")
        if isinstance(value, list):
            if len(value) < node.get("minItems", 0) or "maxItems" in node and len(value) > node["maxItems"]:
                fail("array length differs from its declared bounds")
            if "items" in node:
                for index, child in enumerate(value):
                    self._validate(child, pointer(location, "items"), instance + "/" + str(index), depth + 1)
        if isinstance(value, dict):
            if set(node.get("required", [])) - value.keys():
                fail("required fields are missing")
            properties = node.get("properties", {})
            for name, child in value.items():
                if name in properties:
                    self._validate(child, pointer(pointer(location, "properties"), name),
                                   pointer(instance, name), depth + 1)
                elif "additionalProperties" in node:
                    if node["additionalProperties"] is False:
                        fail("unknown fields are prohibited")
                    self._validate(child, pointer(location, "additionalProperties"), instance, depth + 1)
