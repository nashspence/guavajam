"""Render bounded inert native records; never execute, import or fetch supplied content."""
import json
import os
from pathlib import Path
import re
import tempfile

from .contracts.cli import render as argument_parser
from .cli import PROFILE as CLI_PROFILE, render_cli
from .schema_profile import PROFILE as SCHEMA_PROFILE
from .schema import render_schema
from .behavior import PROFILE as BEHAVIOR_PROFILE, render_behavior
from .common import (RenderError, INPUT_SCHEMA, LEDGER_SCHEMA, ENCODING,
                     MAX_INPUT_BYTES, MAX_LEDGER_BYTES, canonical, digest, exact_fields)

MAX_OUTPUT_BYTES = 128 * 1024 * 1024
MAX_DOCUMENTS = 10_000


def render_input(value):
    raw = canonical(value)
    if len(raw) > MAX_INPUT_BYTES:
        raise RenderError("render input exceeds the supported profile")
    exact_fields(value, {"schema", "component", "version", "contract"})
    if value["schema"] != INPUT_SCHEMA:
        raise RenderError("unsupported render input")
    if (type(value["component"]) is not str
            or not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", value["component"])
            or type(value["version"]) is not str
            or not re.fullmatch(r"(?:0|[1-9][0-9]*)[.](?:0|[1-9][0-9]*)[.](?:0|[1-9][0-9]*)", value["version"])):
        raise RenderError("invalid component identity or coordinated version")
    contract = value["contract"]
    renderers = {CLI_PROFILE:render_cli, SCHEMA_PROFILE:render_schema, BEHAVIOR_PROFILE:render_behavior}
    if (type(contract) is not dict or type(contract.get("profile")) is not str
            or contract["profile"] not in renderers):
        raise RenderError("unsupported native rendering profile")
    try:
        files, facts = renderers[contract["profile"]](contract, value["component"], value["version"])
    except RenderError:
        raise
    except (TypeError, KeyError, AttributeError, UnicodeError, RecursionError) as exc:
        raise RenderError("unsupported native record shape") from exc
    if len(files) > MAX_DOCUMENTS or sum(map(len, files.values())) > MAX_OUTPUT_BYTES:
        raise RenderError("rendered output exceeds the supported profile")
    coordinates = [tuple(f["coordinate"]) for f in facts]
    if len(set(coordinates)) != len(coordinates):
        raise RenderError("overlapping generated fact ownership")
    ledger = {"schema": LEDGER_SCHEMA, "encoding": ENCODING,
              "component": value["component"], "version": value["version"],
              "input_sha256": digest(raw),
              "files": {name: digest(data) for name, data in sorted(files.items())},
              "facts": sorted(facts, key=lambda f: f["coordinate"])}
    if len(canonical(ledger)) > MAX_LEDGER_BYTES:
        raise RenderError("projection ledger exceeds the supported profile; no truncation is permitted")
    return files, ledger


def unique(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise RenderError("duplicate inert JSON member")
        result[name] = value
    return result


def read_input(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise RenderError("input must be a regular file")
    with path.open("rb") as stream:
        raw = stream.read(MAX_INPUT_BYTES + 1)
    if len(raw) > MAX_INPUT_BYTES:
        raise RenderError("render input exceeds the supported profile")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                      parse_constant=lambda _: (_ for _ in ()).throw(RenderError("non-finite JSON value")))


def write_output(value, output):
    files, ledger = render_input(value)
    output = Path(output).expanduser().absolute()
    if (output.exists() or output.is_symlink() or output.resolve() != output
            or not output.parent.is_dir()):
        raise RenderError("output must be a new directory without symlink ancestors")
    claim = output.with_name(output.name + ".rendering")
    descriptor = os.open(claim, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        os.close(descriptor)
        with tempfile.TemporaryDirectory(prefix=".contract-render-", dir=output.parent) as pending:
            staging = Path(pending) / "complete"
            staging.mkdir(mode=0o700)
            for name, data in files.items():
                path = staging / name
                path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                with path.open("xb") as stream:
                    stream.write(data)
                path.chmod(0o600)
            with (staging / "RENDERING.json").open("xb") as stream:
                stream.write(canonical(ledger))
            (staging / "RENDERING.json").chmod(0o600)
            if output.exists() or output.is_symlink():
                raise RenderError("output appeared during rendering")
            staging.rename(output)
    finally:
        claim.unlink()
    return ledger


def main(argv=None):
    parser = argument_parser()
    args = parser.parse_args(argv)
    try:
        ledger = write_output(read_input(args.input), args.output)
    except (RenderError, ValueError, OSError, TypeError, KeyError, RecursionError):
        parser.exit(1, "Contract rendering failed; verify supported inert input and new output custody.\n")
    print("Rendered " + str(len(ledger["files"])) + " GFM documents and " + str(len(ledger["facts"])) + " native facts.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
