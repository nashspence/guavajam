"""Export optional installed resources without a Git or view dependency."""
import argparse
import os
from pathlib import Path
import shutil
from .resources import ROOT as RESOURCES

EXPORTS = {'credentials': 'storage/credentials.env.example',
           'preview': 'storage/preview.svg'}


def argument_parser(prog=None):
    parser = argparse.ArgumentParser(prog=prog, description=__doc__, epilog="Run with the installed package; no work repository or provider is required. The destination must not exist. Exported credential templates contain placeholders, not credentials.")
    parser.add_argument('name', choices=EXPORTS, help="Name of an installed optional resource.")
    parser.add_argument('--output', type=Path, required=True, help="New destination path for the resource.")
    return parser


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
