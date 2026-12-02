#!/usr/bin/env python3
"""Export one work's verified first-parent edition history from Git objects."""
import argparse
import os
from guavajam.publication_ref import PUBLICATION_REF
from pathlib import Path
import sys
import tempfile

from .publication_protocol import discover
from .catalog import encoded, read_catalog


def export(repo, output, *, ref=PUBLICATION_REF, fingerprints=(), allowed_signers=None, previous=None):
    output = Path(output).absolute()
    if output.is_symlink():
        raise ValueError('catalog destination may not be a symlink')
    old = read_catalog(previous) if previous else (read_catalog(output) if output.exists() else None)
    catalog, evidence = discover(repo, ref=ref, fingerprints=fingerprints, allowed_signers=allowed_signers, previous=old)
    raw = encoded(catalog)
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists() and output.read_bytes() == raw:
        return evidence, False
    fd, name = tempfile.mkstemp(prefix='.catalog-', dir=output.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(raw); stream.flush(); os.fsync(stream.fileno())
        os.replace(name, output)
    finally:
        Path(name).unlink(missing_ok=True)
    return evidence, True


def argument_parser(prog=None):
    parser = argparse.ArgumentParser(prog=prog, description=__doc__, epilog="Use complete SHA-1 Git history and a selected ref or full commit. Git, pinned Pandoc and an independent SSH or GPG verification policy are needed. If the output exists and no previous catalog is supplied, it is the retained checkpoint. Preserve that output independently from the source cache; export does not fetch the remote.")
    parser.add_argument('--repo', type=Path, default=Path('.'), help="Path to the source Git repository.")
    parser.add_argument('--ref', default=PUBLICATION_REF, help="Publication history ref to inspect.")
    parser.add_argument('--output', type=Path, default=Path('.build/guavajam/CATALOG.json'), help="Destination for the verified catalog.")
    parser.add_argument('--previous-catalog', type=Path, help="Previously retained catalog for continuity checks.")
    trust = parser.add_mutually_exclusive_group(required=True)
    trust.add_argument('--trusted-gpg-fingerprint', action='append', default=[], help="Externally trusted GPG fingerprint; repeat for multiple trusted signers.")
    trust.add_argument('--ssh-allowed-signers', type=Path, help="External SSH allowed-signers policy file.")
    return parser


def main(argv=None):
    parser = argument_parser()
    args = parser.parse_args(argv)
    try:
        evidence, changed = export(args.repo, args.output, ref=args.ref, fingerprints=args.trusted_gpg_fingerprint,
                                   allowed_signers=args.ssh_allowed_signers, previous=args.previous_catalog)
    except (ValueError, OSError) as exc:
        print('Catalog export failed: ' + str(exc), file=sys.stderr); return 1
    print(('Wrote' if changed else 'Unchanged'), args.output, 'for', len(evidence['publications']),
          'publication(s) at', evidence['tip'])
    return 0


if __name__ == '__main__':
    sys.exit(main())
