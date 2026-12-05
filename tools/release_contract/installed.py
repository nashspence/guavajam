"""Selected native readout shared by installed observation and publication qualification."""
from importlib.metadata import version
from importlib.resources import files

from guavajam.contracts.cli import asset_versions
from guavajam.contracts.catalog import OBLIGATIONS,STRUCTURE
from .cli import read_parser
from . import behavior,schema,package
from a_guavajam_native_contract_gfm_renderer.common import INPUT_SCHEMA


def inputs():
    return (asset_versions(prog="guavajam asset-pin"),
            files("guavajam.contracts").joinpath("schemas/catalog.schema.json").read_text(),
            dict(OBLIGATIONS))


def compile(parser,catalog_raw,obligations,*,scope):
    contracts={"cli":read_parser(parser,["guavajam","asset-pin"]),
               "json-schema":schema.read_resources({STRUCTURE["$id"]:catalog_raw},STRUCTURE["$id"]),
               "behavior":behavior.read_obligations(obligations)}
    payload=package.prepare([{"schema":INPUT_SCHEMA,"component":"guavajam","version":version("guavajam"),
                             "contract":contract} for contract in contracts.values()],scope=scope)
    return payload,contracts


def current(*,scope):
    return compile(*inputs(),scope=scope)[0]
