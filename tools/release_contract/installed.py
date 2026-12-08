"""Selected native readouts shared by installed observation and publication qualification."""
from importlib.metadata import version
from importlib.resources import files

from guavajam.contracts import cli
from guavajam.contracts.catalog import OBLIGATIONS as CATALOG_OBLIGATIONS,STRUCTURE as CATALOG_STRUCTURE
from guavajam.contracts.s3 import OBLIGATIONS as S3_OBLIGATIONS,STRUCTURE as S3_STRUCTURE
from guavajam.contracts.behavior import obligation_map
from guavajam.contracts.publication import OBLIGATIONS as PUBLICATION_OBLIGATIONS
from guavajam.contracts.source import OBLIGATIONS as SOURCE_OBLIGATIONS
from guavajam.contracts.asset import OBLIGATIONS as ASSET_OBLIGATIONS
from guavajam.contracts.media import OBLIGATIONS as MEDIA_OBLIGATIONS
from .cli import read_parser
from . import behavior,schema,package
from a_guavajam_native_contract_gfm_renderer.common import INPUT_SCHEMA


def qualification_usage():
    """Explicit schema uses for the disposable installed-core release rehearsal."""
    return [{'component':'guavajam','root':CATALOG_STRUCTURE['$id'],'directions':['emitted-output']},
            {'component':'guavajam','root':S3_STRUCTURE['$id'],'directions':['accepted-input']}]


def cli_factories():
    """Derive primary commands from the runtime owner's dispatcher, without importing implementations."""
    result={("guavajam",):cli.dispatch}
    for command,factory in cli.COMMANDS.items():
        result[("guavajam",command)]=getattr(cli,factory)
    result[("python","-m","guavajam.local_assets")]=cli.local_assets
    return result


def inputs():
    parsers={command:factory(prog=" ".join(command)) for command,factory in cli_factories().items()}
    resources={structure["$id"]:files("guavajam.contracts").joinpath("schemas/"+name+".schema.json").read_text()
               for name,structure in (("catalog",CATALOG_STRUCTURE),("s3-configuration",S3_STRUCTURE))}
    return parsers,resources,obligation_map(*CATALOG_OBLIGATIONS.values(),*S3_OBLIGATIONS.values(),*PUBLICATION_OBLIGATIONS.values(),*SOURCE_OBLIGATIONS.values(),*ASSET_OBLIGATIONS.values(),*MEDIA_OBLIGATIONS.values())


def compile(parsers,resources,obligations,*,scope):
    contracts={"cli":{command:read_parser(parser,command) for command,parser in parsers.items()},
               "json-schema":{identity:schema.read_resources({identity:raw},identity) for identity,raw in sorted(resources.items())},
               "behavior":behavior.read_obligations(obligations)}
    selected=[*contracts["cli"].values(),*contracts["json-schema"].values(),contracts["behavior"]]
    payload=package.prepare([{"schema":INPUT_SCHEMA,"component":"guavajam","version":version("guavajam"),
                             "contract":contract} for contract in selected],scope=scope)
    return payload,contracts


def current(*,scope):
    return compile(*inputs(),scope=scope)[0]
