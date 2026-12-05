"""Export optional installed resources without a Git or view dependency."""
from .contracts.cli import starters as argument_parser
from .contracts.resources import EXPORTS
import os
from pathlib import Path
import shutil
from .resources import ROOT as RESOURCES


def main():
    parser = argument_parser()
    args = parser.parse_args()
    source = RESOURCES / EXPORTS[args.name]
    if args.output.exists() or args.output.is_symlink():
        parser.exit(1, 'output must be new\n')
    if source.is_dir():
        shutil.copytree(source, args.output)
    else:
        with open(args.output, 'xb', opener=lambda path, flags: os.open(path, flags, 0o600)) as stream:
            stream.write(source.read_bytes())
    return 0
