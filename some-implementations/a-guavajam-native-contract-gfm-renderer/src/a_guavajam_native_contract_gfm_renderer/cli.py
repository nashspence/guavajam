"""Readable passages for the finite native argparse profile, without importing supplied code."""
import json
import math
from pathlib import PurePosixPath
from .common import RenderError, Fact, _Context, code, plain, exact_fields, document, document_path, context_anchor

PROFILE = "guavajam.argparse.v1"


def text_code(value):
    # JSON quotes keep empty text, whitespace and literal escape sequences
    # distinguishable in the parsed inline Code node.
    return code(json.dumps(value, ensure_ascii=False))


def text_list(value):
    if type(value) is not list or any(type(item) is not str or not item for item in value):
        raise RenderError("expected native names")
    return value


def boolean(value):
    if type(value) is not bool:
        raise RenderError("expected native boolean")
    return value


def literal(value):
    if type(value) is not dict or type(value.get("kind")) is not str:
        raise RenderError("unsupported native literal")
    kind = value["kind"]
    if kind in {"null", "suppressed"}:
        exact_fields(value, {"kind"})
        return "no value (Python None)" if kind == "null" else "the omission sentinel (special value " + code("==SUPPRESS==") + ")"
    if kind in {"text", "path", "boolean", "integer"}:
        exact_fields(value, {"kind", "value"})
        expected = {"text": str, "path": str, "boolean": bool, "integer": int}[kind]
        if type(value["value"]) is not expected:
            raise RenderError("invalid native literal value")
        if kind == "boolean":
            return code("true" if value["value"] else "false")
        if kind == "integer":
            return code(str(value["value"]))
        raw = value["value"]
        rendered = text_code(raw)
        return ("the path " if kind == "path" else "the text ") + rendered
    if kind == "float":
        exact_fields(value, {"kind", "hex"})
        if not isinstance(value["hex"], str):
            raise RenderError("invalid floating literal")
        try:
            number = float.fromhex(value["hex"])
        except ValueError as exc:
            raise RenderError("invalid floating literal") from exc
        if not math.isfinite(number) or number.hex() != value["hex"]:
            raise RenderError("unsupported floating literal")
        return code(str(number)) + " (exact hexadecimal value " + code(value["hex"]) + ")"
    if kind in {"list", "tuple"}:
        exact_fields(value, {"kind", "items"})
        if type(value["items"]) is not list:
            raise RenderError("invalid native sequence")
        values = [literal(item) for item in value["items"]]
        return "an empty " + kind if not values else "the ordered " + kind + " [" + "; ".join(values) + "]"
    if kind == "mapping":
        exact_fields(value, {"kind", "items"})
        if type(value["items"]) is not dict:
            raise RenderError("invalid native mapping")
        values = [text_code(key) + " → " + literal(item) for key, item in sorted(value["items"].items())]
        return "an empty mapping" if not values else "the mapping {" + "; ".join(values) + "}"
    raise RenderError("unsupported native literal kind")


def arity(value):
    if type(value) is not dict:
        raise RenderError("invalid argument arity")
    if value.get("kind") == "fixed":
        exact_fields(value, {"kind", "count"})
        if type(value["count"]) is not int or value["count"] < 0:
            raise RenderError("invalid fixed arity")
        return "Consume exactly " + str(value["count"]) + " argument values."
    exact_fields(value, {"kind"})
    meanings = {"single": "Consume one argument value.",
                "optional": "Consume zero or one argument value.",
                "zero-or-more": "Consume zero or more argument values.",
                "one-or-more": "Consume one or more argument values.",
                "remainder": "Consume all remaining argument values.",
                "parser": "Consume a subcommand followed by the arguments passed to it."}
    if value["kind"] not in meanings:
        raise RenderError("unsupported argument arity")
    return meanings[value["kind"]]


def conversion(value):
    if type(value) is not dict:
        raise RenderError("invalid native converter")
    if value.get("kind") in {"implicit", "none"}:
        exact_fields(value, {"kind"})
        return ("Use the implicit text conversion." if value["kind"] == "implicit"
                else "Conversion is explicitly disabled; retain the input text.")
    if value.get("kind") == "builtin":
        exact_fields(value, {"kind", "identity"})
        meanings = {"text": "Interpret the input as text.",
                    "integer": "Convert the input to an integer.",
                    "float": "Convert the input to a floating-point number.",
                    "path": "Represent the input as a filesystem path; this conversion does not open it."}
        if value["identity"] not in meanings:
            raise RenderError("unsupported native converter")
        return meanings[value["identity"]]
    if value.get("kind") == "adapter":
        exact_fields(value, {"kind", "identity", "description", "obligation"})
        if any(type(value[k]) is not str or not value[k].strip()
               for k in ("identity", "description", "obligation")):
            raise RenderError("adapter lacks declared semantics")
        return (plain(value["description"]) + " Adapter identity: " + text_code(value["identity"])
                + ". Behavioral obligation: " + text_code(value["obligation"]) + ".")
    raise RenderError("unsupported native converter")


def choices(value):
    if type(value) is not dict:
        raise RenderError("invalid native choices")
    if value.get("kind") in {"none", "absent"}:
        exact_fields(value, {"kind"})
        return ("No choices restriction is explicitly configured." if value["kind"] == "none"
                else "No choices restriction is declared; conversion and other constraints still apply.")
    if value.get("kind") != "restricted":
        raise RenderError("unsupported native choices")
    exact_fields(value, {"kind", "values"})
    if type(value["values"]) is not list:
        raise RenderError("invalid native choices")
    values = [literal(v) for v in value["values"]]
    return ("The allowed choice set is empty." if not values else
            "Accept one of these declared choices: " + "; ".join(values) + ".")


def described_literal(value, purpose):
    exact_fields(value, {"declared", "value"})
    declared = boolean(value["declared"])
    rendered = literal(value["value"])
    origin = "explicitly declared" if declared else "inherited from the parser/action default"
    if purpose == "default" and value["value"]["kind"] == "suppressed":
        return "When omitted, do not create this argument's namespace entry. This behavior is " + origin + "."
    return "The " + purpose + " is " + rendered + "; it is " + origin + "."


ACTIONS = {"store": "Store the parsed value in the namespace destination.",
           "store-constant": "When supplied, store the declared constant in the namespace destination.",
           "store-true": "When supplied, store true in the namespace destination.",
           "store-false": "When supplied, store false in the namespace destination.",
           "append": "Append each parsed occurrence to the destination list.",
           "append-constant": "Append the declared constant for each occurrence.",
           "count": "Count occurrences in the namespace destination.",
           "extend": "Extend the destination list with the values from each occurrence.",
           "help": "Display command help and exit successfully.",
           "version": "Display the declared version text and exit successfully."}



def prose(value, empty):
    literal(value)
    if value["kind"] == "text":
        return "The declared text is " + text_code(value["value"]) + "."
    if value["kind"] == "null":
        return empty
    if value["kind"] == "suppressed":
        return "This text is omitted from help."
    raise RenderError("unsupported native help text")


def parameter_fields(value):
    expected = {"identity", "names", "destination", "required", "action", "arity",
                "converter", "default", "constant", "choices", "metavar", "help"}
    if value.get("action") == "version":
        expected.add("version")
    exact_fields(value, expected)
    names = text_list(value["names"])
    if not names or type(value["identity"]) is not str or value["identity"] not in names:
        raise RenderError("invalid native parameter identity")
    if type(value["destination"]) is not str or value["action"] not in ACTIONS:
        raise RenderError("unsupported native parameter")
    fields = {
        "names": "**Spelling.** " + ", ".join(text_code(n) for n in names) + ".",
        "destination": "**Parsed destination.** Store this action's value under " + text_code(value["destination"]) + ".",
        "required": "**Requirement.** " + ("This argument is required." if boolean(value["required"]) else
                                         "This argument is not individually required; alternative-group constraints still apply."),
        "action": "**Action.** " + ACTIONS[value["action"]],
        "arity": "**Number of values.** " + arity(value["arity"]),
        "converter": "**Input conversion.** " + conversion(value["converter"]),
        "default": "**When omitted.** " + described_literal(value["default"], "default"),
        "constant": "**Constant.** " + described_literal(value["constant"], "constant"),
        "choices": "**Choices.** " + choices(value["choices"]),
        "metavar": "**Help display label.** " + described_literal(value["metavar"], "display label"),
        "help": "**Help description.** " + prose(value["help"], "No help description is declared."),
    }
    if "version" in value:
        fields["version"] = "**Version output.** " + literal(value["version"]) + "."
    return fields


def selector(value):
    if value is None:
        return "This grammar has no subcommand selector."
    exact_fields(value, {"destination", "required", "arity", "help", "metavar"})
    return ("Select a subcommand " + ("as required" if boolean(value["required"]) else "optionally")
            + "; store its name under " + text_code(value["destination"]) + ". "
            + arity(value["arity"]) + " Help description: " + literal(value["help"])
            + ". Display label: " + literal(value["metavar"]) + ".")


def positional_order(value):
    order = value["positional_order"]
    if type(order) is not list:
        raise RenderError("invalid native positional argument order")
    expected = {p["identity"] for p in value["parameters"] if not p["names"][0].startswith("-")}
    actual, selectors, labels = [], 0, []
    for item in order:
        if type(item) is not dict:
            raise RenderError("invalid native positional slot")
        if item.get("kind") == "parameter":
            exact_fields(item,{"kind","identity"})
            actual.append(item["identity"])
            labels.append(text_code(item["identity"]))
        elif item.get("kind") == "subcommand":
            exact_fields(item,{"kind"})
            selectors += 1
            labels.append("the subcommand selector")
        else:
            raise RenderError("unsupported native positional slot")
    if (len(set(actual)) != len(actual) or set(actual) != expected
            or selectors != (value["subcommand_selection"] is not None)):
        raise RenderError("native positional order does not own every positional slot exactly once")
    return ("This parser has no positional argument slots." if not labels else
            "Consume positional slots in this order: " + " → ".join(labels) + ".")


def command_fields(value):
    exact_fields(value["settings"], {"allow_abbrev", "exit_on_error", "prefix_chars",
                                     "argument_default", "namespace_defaults"})
    settings = value["settings"]
    if settings["prefix_chars"] != "-":
        raise RenderError("unsupported option prefix")
    fields = {
        "description": "**Purpose.** " + prose(value["description"], "No command description is declared."),
        "context": "**Operating context.** " + prose(value["context"], "No additional context is declared."),
        "usage": "**Invocation display.** " + ("Use parser-derived usage." if value["usage"].get("kind") == "null"
                                               else literal(value["usage"]) + "."),
        "subcommand_selection": "**Subcommand selection.** " + selector(value["subcommand_selection"]),
        "positional_order": "**Positional argument order.** " + positional_order(value),
    }
    for name in ("description", "context", "usage"):
        literal(value[name])
    facts = [(("command", key), value[key], text) for key, text in fields.items()]
    settings_text = {
        "allow_abbrev": "**Long-option abbreviation.** " + ("Accept an unambiguous abbreviation." if boolean(settings["allow_abbrev"])
                                                            else "Require a complete declared spelling."),
        "exit_on_error": "**Parse-error handling.** " + ("Use argparse's ordinary exit-on-error handling." if boolean(settings["exit_on_error"])
                                                         else "Disable argparse's exit-on-error handling for argument conversion errors."),
        "prefix_chars": "**Option prefix characters.** " + text_code(settings["prefix_chars"]) + ".",
        "argument_default": "**Parser-wide argument default.** " + literal(settings["argument_default"]) + ".",
        "namespace_defaults": "**Namespace defaults.** " + literal(settings["namespace_defaults"]) + ".",
    }
    facts.extend((("setting", key), settings[key], text) for key, text in settings_text.items())
    return facts


def render_cli(record, component, version):
    files, ledger = {}, []

    def navigation(subject, destinations):
        if not destinations:return []
        links=[]
        for target,owner,label in destinations:
            path=document_path(component,"cli",(*owner,"command"))
            fragment=context_anchor(component,"cli",target,"heading")
            links.append("["+plain(label)+"]("+PurePosixPath(path).name+"#"+fragment+")")
        return [_Context(subject,"navigation","**Related.** "+"; ".join(links)+".")]

    def visit(value,parent=None):
        exact_fields(value, {"profile", "command", "description", "context", "usage", "settings",
                             "parameters", "groups", "subcommand_selection", "positional_order", "subcommands"})
        if value["profile"] != PROFILE:
            raise RenderError("unsupported native CLI profile")
        command = tuple(text_list(value["command"]))
        if not command or len(command) > 16 or any(len(v) > 256 for v in command):
            raise RenderError("unsupported native command identity")
        title=" ".join(command);owner=(*command,"command")
        command_facts=[Fact((*command,*coordinate),payload,text)
                       for coordinate,payload,text in command_fields(value)]
        if any(type(value[key]) is not list for key in ("parameters", "groups", "subcommands")):
            raise RenderError("invalid native CLI collections")
        parameters={}
        for parameter in sorted(value["parameters"],key=lambda item:item["identity"]):
            fields=parameter_fields(parameter);identity=parameter["identity"]
            if identity in parameters:raise RenderError("duplicate native parameter")
            parameters[identity]=(parameter,fields)
        groups={}
        for group in value["groups"]:
            exact_fields(group,{"required","members"})
            members=tuple(sorted(text_list(group["members"])))
            if not members or len(set(members))!=len(members) or members in groups or any(m not in parameters for m in members):
                raise RenderError("invalid native alternative group")
            groups[members]=group
        related=[]
        if parent is not None:related.append(((*parent,"command"),parent," ".join(parent)))
        related.extend(((*command,"parameter",identity),command,identity) for identity in parameters)
        related.extend(((*command,"alternatives",*members),command,"Alternatives: "+", ".join(members)) for members in sorted(groups))
        names=set()
        for child in sorted(value["subcommands"],key=lambda item:item["name"]):
            exact_fields(child,{"name","aliases","parser"});name=child["name"]
            if type(name) is not str or not name or name in names or child["parser"].get("command")!=[*command,name]:
                raise RenderError("invalid native subcommand identity")
            names.add(name);aliases=text_list(child["aliases"])
            command_facts.append(Fact((*command,"subcommand",name,"aliases"),aliases,
                "**Subcommand aliases for "+plain(name)+".** "+
                (", ".join(text_code(alias) for alias in aliases)+"." if aliases else "No aliases are declared.")))
            child_command=tuple(child["parser"]["command"])
            related.append(((*child_command,"command"),child_command," ".join(child_command)))
            visit(child["parser"],command)
        blocks=[_Context(owner,"heading","## Invocation"),*navigation(owner,related),*command_facts]
        for identity,(parameter,fields) in parameters.items():
            subject=(*command,"parameter",identity)
            related=[(owner,command,title)]
            related.extend(((*command,"alternatives",*members),command,"Alternatives: "+", ".join(members))
                           for members in sorted(groups) if identity in members)
            blocks.extend([_Context(subject,"heading","## "+plain("Parameter "+identity)),*navigation(subject,related)])
            blocks.extend(Fact((*subject,key),parameter[key],text) for key,text in fields.items())
        for members,group in sorted(groups.items()):
            subject=(*command,"alternatives",*members)
            related=[(owner,command,title),*(((*command,"parameter",member),command,member) for member in members)]
            blocks.extend([_Context(subject,"heading","## "+plain("Argument alternatives: "+", ".join(members))),
                           *navigation(subject,related),
                Fact((*subject,"members"),group["members"],"**Members.** "+", ".join(text_code(member) for member in group["members"])+"."),
                Fact((*subject,"required"),group["required"],"**Selection.** "+
                     ("Choose exactly one member." if boolean(group["required"]) else "Choose at most one member."))])
        path,raw,entries=document(component,version,"cli",owner,title,blocks)
        if path in files:raise RenderError("duplicate native CLI command")
        files[path]=raw;ledger.extend(entries)

    visit(record)
    return files,ledger
