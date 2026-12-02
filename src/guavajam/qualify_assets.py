"""Qualify one exact committed draft using private storage, without release authority."""
import argparse
import json
from pathlib import Path
import sys
import subprocess
from .asset_policy import AssetError, load_policy
from .asset_storage import S3, credentials
from .private_assets import PrivateAssets
from .source_archive import references
from .source_snapshot import snapshot
from .validate_sources import validate_repository
from .verify_source_assets import verify_source_assets


def qualify(repo, revision, *, store=None, require_retention=False):
    manuscript = Path('content/manuscript.md')
    with snapshot(repo, revision) as (root, files):
        if manuscript not in files:
            raise AssetError('draft manuscript is absent')
        errors = validate_repository(root, files, enforce_version=True)
        if errors:
            raise AssetError('draft source validation failed')
        selected = [path for path in files if path.is_relative_to(manuscript.parent)]
        urls = references(root, files, str(manuscript))
        if urls:
            store = store or S3(credentials(repo), operation='inspect')
            reader = PrivateAssets(store, load_policy(root), require_retention=require_retention)
            mappings = reader.verify(root, selected)
            expected = {'sha256/' + '.'.join(load_policy(root).parse(url)) for url in urls}
            if set(mappings) != expected:
                raise AssetError('qualification inventory differs')
        else:
            verify_source_assets(root, paths=selected)
            mappings = {}
    return mappings


def argument_parser(prog=None):
    parser = argparse.ArgumentParser(prog=prog, description=__doc__, epilog="Select a source repository and a full committed draft SHA. The pinned Pandoc is required. Managed references require an approved asset origin and private read authority (S3_ENV or documented storage configuration). No credentials are needed for text-only source. Does not authorize public delivery.")
    parser.add_argument('--repo', type=Path, default=Path('.'), help="Path to the source Git repository.")
    parser.add_argument('--revision', required=True, help="Exact committed draft to qualify.")
    parser.add_argument('--require-retention', action='store_true', help="Require current verified Object Lock protection for every asset.")
    return parser


def main(argv=None):
    parser = argument_parser()
    args = parser.parse_args(argv)
    try:
        items = qualify(args.repo, args.revision, require_retention=args.require_retention)
        print(json.dumps({'revision': args.revision, 'assets': len(items),
                          'privately_verified': True, 'public_delivery_verified': False}, sort_keys=True))
        return 0
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        print('Private asset qualification failed; no public changes made.', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
