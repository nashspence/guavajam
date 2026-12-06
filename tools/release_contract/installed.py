"""Selected native readouts shared by installed observation and publication qualification."""
from importlib.metadata import version
from importlib.resources import files

from guavajam.contracts import cli
from guavajam.contracts.catalog import OBLIGATIONS,STRUCTURE
from .cli import read_parser
from . import behavior,schema,package
from a_guavajam_native_contract_gfm_renderer.common import INPUT_SCHEMA


def cli_factories():
    """Derive primary commands from the runtime owner's dispatcher, without importing implementations."""
    result={("guavajam",):cli.dispatch}
    for command,factory in cli.COMMANDS.items():
        result[("guavajam",command)]=getattr(cli,factory)
    result[("python","-m","guavajam.local_assets")]=cli.local_assets
    return result


def inputs():
    parsers={command:factory(prog=" ".join(command)) for command,factory in cli_factories().items()}
    return (parsers,files("guavajam.contracts").joinpath("schemas/catalog.schema.json").read_text(),
            dict(OBLIGATIONS))


def compile(parsers,catalog_raw,obligations,*,scope):
    contracts={"cli":{command:read_parser(parser,command) for command,parser in parsers.items()},
               "json-schema":schema.read_resources({STRUCTURE["$id"]:catalog_raw},STRUCTURE["$id"]),
               "behavior":behavior.read_obligations(obligations)}
    selected=[*contracts["cli"].values(),contracts["json-schema"],contracts["behavior"]]
    payload=package.prepare([{"schema":INPUT_SCHEMA,"component":"guavajam","version":version("guavajam"),
                             "contract":contract} for contract in selected],scope=scope)
    return payload,contracts


def current(*,scope):
    return compile(*inputs(),scope=scope)[0]
