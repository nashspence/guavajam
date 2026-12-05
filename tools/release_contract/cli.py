"""Finite inert argparse readouts from native grammar owners; no documentation rendering."""
import argparse
from dataclasses import dataclass
import math
from pathlib import Path

PROFILE = "guavajam.argparse.v1"


class CliProfileError(ValueError):
    pass


@dataclass(frozen=True)
class ConverterAdapter:
    identity: str
    description: str
    obligation: str

    def record(self):
        if any(not isinstance(v, str) or not v.strip() for v in
               (self.identity, self.description, self.obligation)):
            raise CliProfileError("custom converter requires semantics and a conformance obligation")
        return {"kind": "adapter", "identity": self.identity,
                "description": self.description, "obligation": self.obligation}


def literal(value):
    if value is argparse.SUPPRESS:
        return {"kind": "suppressed"}
    if value is None:
        return {"kind": "null"}
    if type(value) in {str, bool, int}:
        return {"kind": {str: "text", bool: "boolean", int: "integer"}[type(value)], "value": value}
    if type(value) is float and math.isfinite(value):
        return {"kind": "float", "hex": value.hex()}
    if isinstance(value, Path):
        return {"kind": "path", "value": str(value)}
    if type(value) in {tuple, list}:
        return {"kind": "tuple" if type(value) is tuple else "list",
                "items": [literal(item) for item in value]}
    if type(value) is dict and all(type(key) is str for key in value):
        return {"kind": "mapping", "items": {key: literal(value[key]) for key in sorted(value)}}
    raise CliProfileError("unsupported argparse literal")


ACTIONS = {
    argparse._StoreAction: "store",
    argparse._StoreConstAction: "store-constant",
    argparse._StoreTrueAction: "store-true",
    argparse._StoreFalseAction: "store-false",
    argparse._AppendAction: "append",
    argparse._AppendConstAction: "append-constant",
    argparse._CountAction: "count",
    argparse._ExtendAction: "extend",
    argparse._HelpAction: "help",
    argparse._VersionAction: "version",
}
CONVERTERS = {str: "text", int: "integer", float: "float", Path: "path"}


def supplied(owner):
    value = getattr(owner, "_guavajam_declared_fields", None)
    if not isinstance(value, frozenset):
        raise CliProfileError("argparse construction must use the native declaration boundary")
    return value


def conversion(action, adapters):
    if action.type is None:
        return {"kind": "none" if "type" in supplied(action) else "implicit"}
    for converter, identity in CONVERTERS.items():
        if action.type is converter:
            return {"kind": "builtin", "identity": identity}
    try:
        adapter = adapters.get(action.type)
    except TypeError:
        adapter = None
    if adapter is not None:
        return adapter.record()
    raise CliProfileError("unsupported argparse converter; declare and qualify an adapter")


def choices(action):
    if action.choices is None:
        return {"kind": "none" if "choices" in supplied(action) else "absent"}
    if type(action.choices) not in {list, tuple, dict}:
        raise CliProfileError("unsupported argparse choices container")
    if len(action.choices) > 4096:
        raise CliProfileError("argparse choices exceed the supported profile")
    return {"kind": "restricted", "values": [literal(v) for v in action.choices]}


def arity(value):
    if value is None:
        return {"kind": "single"}
    if type(value) is int and value >= 0:
        return {"kind": "fixed", "count": value}
    if value in {"?": "optional", "*": "zero-or-more", "+": "one-or-more",
                 argparse.REMAINDER: "remainder", argparse.PARSER: "parser"}:
        return {"kind": {"?": "optional", "*": "zero-or-more", "+": "one-or-more",
                         argparse.REMAINDER: "remainder", argparse.PARSER: "parser"}[value]}
    raise CliProfileError("unsupported argparse arity")


def parameter_identity(action):
    names = action.option_strings
    return min((name for name in names if name.startswith("--")), default=min(names)) if names else action.dest


def parameter(action, adapters):
    if type(action) not in ACTIONS:
        raise CliProfileError("unsupported argparse action")
    supplied(action)
    if not isinstance(action.dest, str):
        raise CliProfileError("unsupported argparse destination")
    result = {
        "identity": parameter_identity(action),
        "names": list(action.option_strings) or [action.dest],
        "destination": action.dest,
        "required": action.required,
        "action": ACTIONS[type(action)],
        "arity": arity(action.nargs),
        "converter": conversion(action, adapters),
        "default": {"declared": "default" in supplied(action), "value": literal(action.default)},
        "constant": {"declared": "const" in supplied(action), "value": literal(action.const)},
        "choices": choices(action),
        "metavar": {"declared": "metavar" in supplied(action), "value": literal(action.metavar)},
        "help": literal(action.help),
    }
    if isinstance(action, argparse._VersionAction):
        result["version"] = literal(action.version)
    return result


def read_parser(parser, command, *, adapters=None):
    adapters = {} if adapters is None else adapters
    supplied(parser)
    if (parser.prefix_chars != "-" or parser.fromfile_prefix_chars is not None
            or parser.conflict_handler != "error" or parser.formatter_class is not argparse.HelpFormatter
            or any(group not in (parser._positionals, parser._optionals) for group in parser._action_groups)):
        raise CliProfileError("unsupported argparse parser settings")
    if (not isinstance(command, (list, tuple)) or not command
            or any(not isinstance(part, str) or not part for part in command)):
        raise CliProfileError("native command identity is required")
    parameters, subcommands, selectors = [], [], []
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            supplied(action)
            if type(action) is not argparse._SubParsersAction:
                raise CliProfileError("unsupported argparse subcommand action")
            seen = set()
            for name, child in action.choices.items():
                if id(child) in seen:
                    continue
                seen.add(id(child))
                aliases = sorted(key for key, value in action.choices.items() if value is child and key != name)
                subcommands.append({"name": name, "aliases": aliases,
                                    "parser": read_parser(child, [*command, name], adapters=adapters)})
            selectors.append({"destination": action.dest, "required": action.required,
                              "arity": arity(action.nargs), "help": literal(action.help),
                              "metavar": literal(action.metavar)})
        else:
            parameters.append(parameter(action, adapters))
    identities = [p["identity"] for p in parameters]
    if len(set(identities)) != len(identities) or len(selectors) > 1:
        raise CliProfileError("ambiguous native CLI identity")
    groups = []
    for group in parser._mutually_exclusive_groups:
        supplied(group)
        members = sorted(parameter_identity(a) for a in group._group_actions)
        if not members or any(member not in identities for member in members):
            raise CliProfileError("unsupported argparse group membership")
        groups.append({"required": group.required, "members": members})
    if len({tuple(group["members"]) for group in groups}) != len(groups):
        raise CliProfileError("ambiguous native CLI group identity")
    return {
        "profile": PROFILE, "command": list(command),
        "description": literal(parser.description), "context": literal(parser.epilog),
        "usage": literal(parser.usage),
        "settings": {"allow_abbrev": parser.allow_abbrev, "exit_on_error": parser.exit_on_error,
                     "prefix_chars": parser.prefix_chars, "argument_default": literal(parser.argument_default),
                     "namespace_defaults": literal(parser._defaults)},
        "parameters": sorted(parameters, key=lambda p: p["identity"]),
        "groups": sorted(groups, key=lambda g: g["members"]),
        "subcommand_selection": selectors[0] if selectors else None,
        "subcommands": sorted(subcommands, key=lambda c: c["name"]),
    }


def _reader_facts(record):
    """Enumerate native readout fields before any renderer selects its passages."""
    if (record.get("profile") != PROFILE or set(record) !=
            {"profile", "command", "description", "context", "usage", "settings", "parameters",
             "groups", "subcommand_selection", "subcommands"}):
        raise CliProfileError("unsupported native CLI readout")
    command = tuple(record["command"])
    for key in ("description", "context", "usage", "subcommand_selection"):
        yield (*command, "command", key), record[key], (*command, "command")
    for key, value in record["settings"].items():
        yield (*command, "setting", key), value, (*command, "command")
    for item in record["parameters"]:
        for key, value in item.items():
            if key != "identity":
                yield (*command, "parameter", item["identity"], key), value, (*command, "parameter", item["identity"])
    for group in record["groups"]:
        # Membership, rather than group number/title/source position, identifies this relationship.
        coordinate = (*command, "alternatives", *sorted(group["members"]))
        yield (*coordinate, "members"), group["members"], coordinate
        yield (*coordinate, "required"), group["required"], coordinate
    for child in record["subcommands"]:
        yield (*command, "subcommand", child["name"], "aliases"), child["aliases"], (*command, "command")
        yield from _reader_facts(child["parser"])


def reader_facts(record):
    for coordinate, value, _ in _reader_facts(record):
        yield coordinate, value


def reader_subjects(record):
    return {coordinate:subject for coordinate, _, subject in _reader_facts(record)}
