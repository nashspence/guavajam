"""Command grammar for rendering inert native records into a new output directory."""
from pathlib import Path
from guavajam.contracts.argparse import ArgumentParser


def render(prog=None):
    parser = ArgumentParser(prog=prog, description=__doc__,
        epilog="Input is bounded inert JSON for an explicitly supported native profile. Output must be new. Rendering does not establish release qualification, publisher trust or publication acceptance.")
    parser.add_argument("--input", type=Path, required=True, help="Inert native contract render input.")
    parser.add_argument("--output", type=Path, required=True, help="New directory for GFM and its rendering ledger.")
    return parser
