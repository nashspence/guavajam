"""Launch the optional static website preview from a publication checkout.

Only exact committed author branches are read.
Docker runs an independently pinned GuavaJam image with read-only source,
optional read-only private S3 access; no source program
runs with either credential. No Docker socket is mounted inside the container.
"""
import argparse
import importlib.metadata
import json
import os
from pathlib import Path
import re
import secrets
import stat
import subprocess
import sys
import tempfile

from guavajam.asset_policy import AssetError

SHA = re.compile(r'[a-f0-9]{40}\Z')
DIGEST_IMAGE = re.compile(r'[A-Za-z0-9._:/-]+@sha256:[a-f0-9]{64}\Z')


def command(*args, cwd=None, check=True):
    result = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=60, check=False)
    if check and result.returncode:
        raise AssetError('Git or Docker preparation failed; details withheld')
    return result


def source_ref(repo):
    name = command('git', 'symbolic-ref', '--quiet', '--short', 'HEAD', cwd=repo).stdout.strip()
    if not name or not re.fullmatch(r'[A-Za-z0-9._/-]+', name) or '..' in name:
        raise AssetError('preview requires a named committed authoring branch')
    return 'refs/heads/' + name


def image():
    selected = os.environ.get('GUAVAJAM_PREVIEW_IMAGE')
    if selected:
        if not DIGEST_IMAGE.fullmatch(selected):
            raise AssetError('operator preview image must be digest pinned')
        return selected, None
    try:
        distribution = importlib.metadata.distribution('a-guavajam-static-website-generator')
        source = json.loads(distribution.read_text('direct_url.json'))
        sha = source['vcs_info']['commit_id']
        if (source['url'].rstrip('/').removesuffix('.git') != 'https://github.com/nashspence/guavajam'
                or not SHA.fullmatch(sha) or source.get('subdirectory') != 'some-implementations/a-guavajam-static-website-generator'):
            raise ValueError()
    except (ValueError, KeyError, AttributeError, TypeError, importlib.metadata.PackageNotFoundError):
        raise AssetError('preview requires the exact installed GuavaJam Git pin or a digest-pinned image') from None
    return 'a-guavajam-static-website-generator-preview:sha-' + sha[:12], sha


def safe_file(repo, file, *, owner_only=False):
    candidate = Path(file).expanduser()
    if candidate.is_symlink():
        raise AssetError('private preview inputs cannot be symlinks')
    candidate = candidate.resolve(strict=True)
    if candidate.is_relative_to(repo) or not candidate.is_file():
        raise AssetError('preview trust/storage files must be regular files outside the source checkout')
    info = candidate.stat()
    if owner_only and (info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) & 0o077):
        raise AssetError('private asset credentials must be owner-only')
    return candidate


def run(repo, *, port=8082, site_origin=None):
    from .icons import normalize_site_origin
    site_origin = normalize_site_origin(site_origin)
    repo = Path(repo).expanduser().resolve(strict=True)
    if not 1 <= port <= 65535:
        raise AssetError('select a valid preview port')
    ref = source_ref(repo)
    selected, pin = image()
    private_env = os.environ.get('S3_ENV')
    if private_env:
        private_env = safe_file(repo, private_env, owner_only=True)
    with tempfile.TemporaryDirectory(prefix='guavajam-preview-') as temporary:
        state = Path(temporary)
        key = state/'session.key'
        token = secrets.token_hex(32)
        key.write_text(token);key.chmod(0o600)
        env = ['-e', 'GUAVAJAM_PREVIEW_REPO=/source',
               '-e', 'GUAVAJAM_PREVIEW_REF='+ref,
               '-e', 'GUAVAJAM_PREVIEW_ORIGIN=http://127.0.0.1:'+str(port),
               '-e', 'GUAVAJAM_PREVIEW_TOKEN_FILE=/run/secrets/session.key']
        if site_origin is not None:
            env += ['-e', 'GUAVAJAM_SITE_ORIGIN='+site_origin]
        if private_env:
            env += ['-e', 'S3_ENV=/run/secrets/readonly.env']
        if pin and command('docker', 'image', 'inspect', selected, check=False).returncode:
            # Build only the exact source revision pinned by the installed generator;
            # never select an unreviewed feature branch or floating latest image.
            subprocess.run(['docker', 'build', '--target', 'preview', '--file', 'some-implementations/a-guavajam-static-website-generator/Dockerfile', '--tag', selected,
                            'https://github.com/nashspence/guavajam.git?ref='+pin], check=True)
        mounts = []
        inputs = [(repo, '/source'), (key, '/run/secrets/session.key')]
        if private_env:
            inputs.append((private_env, '/run/secrets/readonly.env'))
        for path, destination in inputs:
            mounts.extend(['--mount', f'type=bind,src={path},dst={destination},readonly'])
        argv = ['docker', 'run', '--rm', '--init', '--read-only', '--cap-drop', 'ALL',
                '--security-opt', 'no-new-privileges', '--user', str(os.getuid())+':'+str(os.getgid()),
                '--tmpfs', '/tmp', '--mount', f'type=bind,src={state},dst=/state',
                '--publish', '127.0.0.1:'+str(port)+':8080', *mounts, *env, selected]
        print('GuavaJam complete private site preview:', flush=True)
        print('http://127.0.0.1:'+str(port)+'/_session?token='+token, flush=True)
        print('Source: '+ref+' (committed snapshot). Ctrl+C stops preview. No public release.', flush=True)
        return subprocess.run(argv, check=False).returncode


def argument_parser(prog=None):
    parser=argparse.ArgumentParser(prog=prog, description=__doc__, epilog="Use Docker and an independently reviewed digest-pinned GUAVAJAM_PREVIEW_IMAGE, a local committed work repository, and a free local port. If the work uses private assets, provide owner-only read-only S3_ENV. Do not mount publisher signing keys or release credentials.")
    from .icons import normalize_site_origin
    parser.add_argument('--repo', default='.', help="Path to the source Git repository.")
    parser.add_argument('--site-origin', type=normalize_site_origin, help='Optional deployed HTTP(S) origin for link classification')
    parser.add_argument('--port', type=int, default=8082, help="Local preview service port.")
    return parser


def main(argv=None):
    parser = argument_parser()
    args = parser.parse_args(argv)
    try:
        return run(args.repo, port=args.port, site_origin=args.site_origin)
    except (AssetError, OSError, subprocess.SubprocessError):
        print('Unable to start private preview. Check Docker and private read credentials.', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
