"""One-time GitHub repository bootstrap; never part of ordinary authoring or publication."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import re
import subprocess
import sys

import yaml

from .resources import ROOT as RESOURCES
from .publication_ref import PUBLICATION_REF, PUBLICATION_BRANCH

NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9][A-Za-z0-9_.-]{0,99}\Z')
SHA = re.compile(r'[0-9a-f]{40}\Z')
KEY = re.compile(r'[A-Z][A-Z0-9_]*\Z')


class BootstrapError(ValueError):
    pass


def dotenv(path):
    """Read a small literal key=value file; never evaluate shell code or expansion."""
    path = Path(path).expanduser().resolve(strict=True)
    if not path.is_file() or path.stat().st_size > 32768:
        raise BootstrapError('environment file must be a regular file under 32 KiB')
    values = {}
    for line in path.read_text('utf-8').splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        if '=' not in line:
            raise BootstrapError('environment requires literal KEY=value lines')
        key, value = line.split('=', 1)
        key, value = key.strip(), value.strip()
        if not KEY.fullmatch(key) or key in values:
            raise BootstrapError('invalid or repeated environment key')
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if '\x00' in value or '\n' in value or '\r' in value or '$(' in value or '`' in value:
            raise BootstrapError('environment values must be literal, not shell expressions')
        values[key] = value
    return values, path


def required(env, name):
    value = env.get(name, '')
    if not value or value.isspace():
        raise BootstrapError('missing ' + name + ' in environment file')
    return value


def command(*args, cwd=None, env=None, data=None):
    try:
        result = subprocess.run(args, cwd=cwd, env=env, input=data, capture_output=True,
                                text=True, timeout=180, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise BootstrapError('required Git/GitHub command is unavailable') from exc
    if result.returncode:
        raise BootstrapError('command failed: ' + ' '.join(args[:3]) +
                             ' (check Git signing, GitHub permissions and repository state)')
    return result.stdout.strip()


def git(repo, *args, data=None):
    return command('git', *args, cwd=repo, data=data)


def push(repo, args, env):
    # GitHub CLI credentials are local bootstrap inputs, never written into a remote URL.
    return command('git', '-c', 'credential.helper=',
                   '-c', 'credential.https://github.com.helper=!gh auth git-credential',
                   'push', *args, cwd=repo, env=env)


def put(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as stream:
        stream.write(content)


def from_template(name, ref):
    source = (RESOURCES / 'templates/github' / name).read_text('utf-8')
    if source.count('@@GUAVAJAM_REF@@') != 1:
        raise BootstrapError('invalid packaged workflow template')
    return source.replace('@@GUAVAJAM_REF@@', ref).replace('@@GUAVAJAM_PUBLICATION_REF@@', PUBLICATION_REF)


def authorized_signers(value, env_file, repo):
    file = Path(value).expanduser()
    if not file.is_absolute():
        file = env_file.parent / file
    file = file.resolve(strict=True)
    if file.is_relative_to(repo) or not file.is_file() or not (0 < file.stat().st_size <= 65536):
        raise BootstrapError('SSH allowed-signers file must be external, nonempty and bounded')
    data = file.read_text('utf-8')
    if not all(line.count(' ssh-') == 1 or line.startswith('#') or not line.strip()
               for line in data.splitlines()):
        raise BootstrapError('expected SSH allowed-signers entries, not private keys')
    return file, data


IGNORE = '.env\n.env.*\n.build/\n__pycache__/\n'


def draft_document(env):
    title = required(env, 'GUAVAJAM_TITLE')
    author = required(env, 'GUAVAJAM_AUTHOR')
    if any('\n' in value or '\r' in value for value in (title, author)):
        raise BootstrapError('bibliographic fields must be single lines')
    language = env.get('GUAVAJAM_LANGUAGE', 'en')
    if not re.fullmatch(r'[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*', language):
        raise BootstrapError('invalid GUAVAJAM_LANGUAGE')
    facts = {'schema': 'guavajam.work.v1', 'title': title, 'author': author,
             'language': language, 'rights': env.get('GUAVAJAM_RIGHTS', 'all-rights-reserved')}
    return '---\n' + yaml.safe_dump(facts, sort_keys=False, allow_unicode=True) + '---\n\nReplace this paragraph with your manuscript.\n'


def make_work(repo, env, env_file, ref):
    document = draft_document(env)
    signer_data = None
    if env.get('GUAVAJAM_ALLOWED_SIGNERS'):
        _, signer_data = authorized_signers(env['GUAVAJAM_ALLOWED_SIGNERS'], env_file, repo)
    put(repo / 'content/manuscript.md', document)
    put(repo / '.gitignore', IGNORE)
    put(repo / 'README.md', '# ' + env['GUAVAJAM_TITLE'] + '\n\nThe work lives in `content/` on `' +
        PUBLICATION_BRANCH + '`. Trusted signed content changes on that first-parent history publish editions.\n')
    put(repo / '.github/workflows/verify.yml', from_template('verify-work.yml', ref))
    git(repo, 'add', '--', '.gitignore', 'README.md', '.github/workflows/verify.yml')
    git(repo, 'commit', '--no-gpg-sign', '-m', 'Initialize work administration')
    return signer_data


def finish_work(repo, name, env, state):
    # The first publication remains unborn until the publisher signs content.
    # Software/administrative history is never merged into the work.
    git(repo, 'switch', '--orphan', PUBLICATION_BRANCH)
    put(repo / '.gitignore', IGNORE)


def configure_work(repo, name, env, signer_data):
    if not signer_data:
        return
    command('gh', 'secret', 'set', 'GUAVAJAM_ALLOWED_SIGNERS', '--repo', name,
            env=env, data=signer_data)


def bootstrap(settings, output, *, local=False, initialize=make_work,
              configure_remote=configure_work, finish=None):
    """Create a repository; optional consumers supply their own initialization hooks."""
    env, env_file = dotenv(settings)
    name = required(env, 'GUAVAJAM_REPO')
    if not NAME.fullmatch(name) or '..' in name or name.endswith('.git'):
        raise BootstrapError('GUAVAJAM_REPO must be owner/repository')
    ref = required(env, 'GUAVAJAM_TOOL_REF')
    if not SHA.fullmatch(ref):
        raise BootstrapError('GUAVAJAM_TOOL_REF must be a pinned 40-character Git commit SHA')
    repo = (Path(output) if output else Path(name.split('/', 1)[1])).expanduser().absolute()
    if repo.exists() or repo.is_symlink() or repo.resolve() != repo:
        raise BootstrapError('output must be a new directory without symlink ancestors')
    if env_file.is_relative_to(repo):
        raise BootstrapError('environment file must be outside the new repository')
    repo.mkdir(parents=True, exist_ok=False)
    git(repo, 'init', '-b', 'main')
    state = initialize(repo, env, env_file, ref)
    if not local:
        gh_env = {**os.environ, **{k: v for k, v in env.items() if k == 'GH_TOKEN'}}
        command('gh', 'repo', 'create', name, '--public', '--source', str(repo), '--remote', 'origin',
                env=gh_env)
        if configure_remote is not None:
            configure_remote(repo, name, gh_env, state)
        push(repo, ('-u', 'origin', 'main'), gh_env)
    complete = finish_work if finish is None and initialize is make_work else finish
    if complete is not None:
        complete(repo, name, None if local else gh_env, state)
    print('Initialized repository:', repo)
    if local:
        print('Local-only bootstrap: no GitHub repository or secrets were created.')
    return repo


def attach(settings, source, output):
    """Create a private draft worktree without modifying the software checkout."""
    env, _ = dotenv(settings)
    document = draft_document(env)
    source = Path(source).expanduser().absolute()
    if source.resolve(strict=True) != source or Path(git(source, 'rev-parse', '--show-toplevel')) != source:
        raise BootstrapError('attach requires an existing repository root without symlink ancestors')
    destination = Path(output).expanduser().absolute()
    if (destination.exists() or destination.is_symlink() or destination.resolve() != destination
            or destination.is_relative_to(source)):
        raise BootstrapError('worktree output must be a new directory outside the source checkout')
    if git(source, 'for-each-ref', '--format=%(refname)', PUBLICATION_REF):
        raise BootstrapError('the repository already has a publication branch')
    git(source, 'worktree', 'add', '--orphan', '-b', PUBLICATION_BRANCH, str(destination))
    put(destination / '.gitignore', IGNORE)
    put(destination / 'content/manuscript.md', document)
    return destination


def argument_parser(prog=None):
    parser = argparse.ArgumentParser(prog=prog, description=__doc__, epilog="New work: supply a literal external environment file containing GUAVAJAM_REPO (owner/name), GUAVAJAM_TOOL_REF (full reviewed software SHA), GUAVAJAM_TITLE and GUAVAJAM_AUTHOR, even with --local. Git needs a configured commit identity; --output must be a new directory. Remote creation additionally needs gh authentication and permission to create the public repository and any configured signer secret. Attachment instead needs an existing software repository without a publication branch, title/author settings and a new external worktree. Signing and acceptance are separate.")
    parser.add_argument('kind', choices=('work',), help="Initialize a new work repository.")
    parser.add_argument('--env', type=Path, required=True, help="Explicit configuration environment file.")
    parser.add_argument('--output', type=Path, help="Destination for the new local repository or worktree.")
    parser.add_argument('--local', action='store_true', help='Initialize locally, without GitHub operations')
    parser.add_argument('--attach', type=Path, help='Existing software repository; create a local orphan worktree')
    return parser


def main(argv=None):
    parser = argument_parser()
    args = parser.parse_args(argv)
    try:
        if args.attach:
            if args.output is None:
                parser.error('--attach requires a new --output worktree directory')
            attach(args.env, args.attach, args.output)
        else:
            bootstrap(args.env, args.output, local=args.local)
    except (BootstrapError, OSError, UnicodeError, yaml.YAMLError, ValueError) as exc:
        parser.exit(1, 'GuavaJam initialization failed: ' + str(exc) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
