#!/usr/bin/env python3
"""Qualify an exact content snapshot privately; never sign or authorize delivery."""
from .contracts.cli import prepare_publication as argument_parser
from .repository import repository_root
from pathlib import Path
import json
import sys
import subprocess
import time

from .source_snapshot import git
from .asset_policy import AssetError
from .contracts.asset import OBLIGATIONS


def prepare(repo, revision, *, store=None, require_retention=False):
    from .publication_protocol import MANUSCRIPT, content_tree
    from .qualify_assets import qualify
    mappings = qualify(repo, revision, store=store, require_retention=require_retention)
    assets = [{'key': key, **mapping} for key, mapping in sorted(mappings.items())]
    origin = None
    if assets:
        from .publication_protocol import blob, _json
        from .asset_policy import AssetPolicy
        settings = _json(blob(repo, revision, 'content/asset-policy.json'))
        origin = AssetPolicy(settings['origin']).origin
    declaration=OBLIGATIONS['asset.private-preparation']
    values={'schema': declaration.parameter('schema'), 'revision': revision,
            'source_tree': git(repo, 'rev-parse', revision + '^{tree}').strip().decode(),
            'content_tree': content_tree(repo, revision), 'manuscript': MANUSCRIPT,
            'assets_verified': True, 'public_delivery_verified': False,
            'retention_verified': bool(assets) and all((item['retain_until'] or 0) > int(time.time() * 1000) for item in assets),
            'assets': assets, 'asset_origin': origin}
    return {name:values[name] for name in declaration.parameter('fields')}


def main():
    parser = argument_parser()
    args = parser.parse_args()
    try:
        result = prepare(repository_root(), args.revision, require_retention=args.require_retention)
    except (AssetError, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        print('Publication preparation failed: ' + str(exc), file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
