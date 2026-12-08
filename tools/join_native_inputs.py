"""Join separately observed native inputs using the exact prepared renderer."""
from pathlib import Path
import argparse
import importlib
import importlib.util
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from guavajam.contracts.encoding import canonical,decode
from release_contract import package
from release_contract.scope import check_source
from workspace import CONTRACT_RENDERER_NAME,GENERATOR_NAME,EXTRACTOR_NAME,MODULES


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",nargs=2,action="append",required=True,metavar=("COMPONENT","PATH"))
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    for name in ("guavajam",CONTRACT_RENDERER_NAME):
        module=importlib.import_module(MODULES[name])
        if not Path(module.__file__).resolve().is_relative_to(Path(sys.prefix).resolve()):
            raise ValueError("native composition requires the exact installed core and renderer")
    for name in (GENERATOR_NAME,EXTRACTOR_NAME):
        if importlib.util.find_spec(MODULES[name]) is not None:
            raise ValueError("native composition must not install unrelated consumers")
    inputs={}
    for name,path in args.input:
        if name in inputs:raise ValueError("duplicate installed native input owner")
        path=Path(path)
        if path.is_symlink() or not path.is_file():raise ValueError("native inputs require regular files")
        with path.open("rb") as stream:raw=stream.read(16*1024*1024+1)
        inputs[name]=decode(raw,maximum=16*1024*1024)
    scope=check_source(Path(__file__).resolve().parents[1])
    value=package.join(inputs,scope=scope,components=set(inputs))
    with args.output.open("xb") as stream:stream.write(canonical(value))


if __name__=="__main__":
    main()
