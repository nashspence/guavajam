"""Observe selected native inputs from an exact prepared component environment."""
from pathlib import Path
import argparse
import importlib
import importlib.util
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from guavajam.contracts.encoding import canonical
from release_contract.consumer_cli import read_component
from workspace import GENERATOR_NAME,EXTRACTOR_NAME,CONTRACT_RENDERER_NAME,MODULES


def observe(component):
    observer=CONTRACT_RENDERER_NAME if component=="guavajam" else component
    if component not in MODULES:raise ValueError("unowned installed native component")
    for name in ("guavajam",observer):
        module=importlib.import_module(MODULES[name])
        if not Path(module.__file__).resolve().is_relative_to(Path(sys.prefix).resolve()):
            raise ValueError("native observation must use exact installed prepared bytes")
    for name in (GENERATOR_NAME,EXTRACTOR_NAME,CONTRACT_RENDERER_NAME):
        if name!=observer and importlib.util.find_spec(MODULES[name]) is not None:
            raise ValueError("an unrelated optional authority is installed")
    if component!="guavajam":return read_component(component,installed=True)
    from release_contract import installed,package
    from release_contract.scope import check_source
    scope=check_source(Path(__file__).resolve().parents[1])
    return list(package.render_inputs(installed.current(scope=scope),scope=scope))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--component",required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    records=observe(args.component)
    with args.output.open("xb") as stream:stream.write(canonical(records))


if __name__=="__main__":
    main()
