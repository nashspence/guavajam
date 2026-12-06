"""Emit selected native CLI inputs from one exact installed optional distribution."""
from pathlib import Path
import argparse
import importlib
from importlib.metadata import distribution
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from guavajam.contracts.encoding import canonical
from release_contract.consumer_cli import read_component


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--component",required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    scripts=list(distribution(args.component).entry_points.select(group="console_scripts"))
    if len(scripts)!=1:raise ValueError("observer requires one installed native console entry")
    installed=importlib.import_module(scripts[0].module.split(".")[0])
    if not Path(installed.__file__).is_relative_to(Path(sys.prefix)):
        raise ValueError("native consumer observation must use installed prepared bytes")
    records=read_component(args.component,installed=True)
    with args.output.open("xb") as stream:stream.write(canonical(records))


if __name__=="__main__":
    main()
