"""Compiler-owned typed adapters; renderer dispatch and exposure discovery stay independent."""
from . import cli, schema, behavior

READERS = {
    cli.PROFILE:("cli",cli),
    schema.PROFILE:("json-schema",schema),
    behavior.PROFILE:("behavior",behavior),
}


def reader(record):
    if type(record) is not dict or type(record.get("profile")) is not str:
        raise ValueError("native contract requires a supported typed profile")
    try:
        return READERS[record["profile"]]
    except KeyError as exc:
        raise ValueError("unsupported native contract profile") from exc
