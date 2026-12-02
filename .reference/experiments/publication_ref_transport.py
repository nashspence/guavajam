"""Reference-only Git transport probe; no GuavaJam dependencies or remote writes.
Run: python .reference/experiments/publication_ref_transport.py
Models the inspected clone/refspec and retention-root selection, not the package.
"""
import os
from pathlib import Path
import subprocess
import tempfile

REF = 'refs/heads/guavajam'
MAIN = 'refs/heads/main'
DIGEST = 'a1' * 32
ENV = {**os.environ, 'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_SYSTEM': os.devnull}


def git(repo, *args, expect=True):
    result = subprocess.run(['git', *map(str, args)], cwd=repo, env=ENV,
                            capture_output=True, text=True, check=False)
    if expect and result.returncode:
        raise RuntimeError(result.stderr)
    return result.stdout.strip() if expect else result.returncode


def has(repo, sha):
    return git(repo, 'cat-file', '-e', sha, expect=False) == 0


def check(name, assertion):
    if not assertion:
        raise AssertionError(name)
    print('PASS', name)


def commit(repo, message):
    git(repo, 'add', '-A')
    git(repo, 'commit', '-qm', message)
    return git(repo, 'rev-parse', 'HEAD')


def clone(root, source, name, branch):
    # file:// forces transport, avoiding local clone's all-object hardlinks.
    path = root / name
    git(root, 'clone', '--bare', '--single-branch', '--branch', branch,
        '--no-tags', '--', source.as_uri(), path)
    return path


def chain(repo, tip):
    return git(repo, 'rev-list', '--first-parent', '--reverse', tip).splitlines()


def objects(repo, tip):
    return set(git(repo, 'rev-list', '--objects', '--no-object-names', tip).splitlines())


def snapshot_objects(repo, tip):
    return {row.split()[2] for row in git(repo, 'ls-tree', '-r', tip).splitlines()}


def probe(root):
    repo = root / 'publisher'; repo.mkdir()
    git(repo, 'init', '-q', '-b', 'main')
    git(repo, 'config', 'user.name', 'Fixture')
    git(repo, 'config', 'user.email', 'fixture@example.test')
    (repo / 'code.py').write_text('print("software")\n')
    software = commit(repo, 'Software')
    git(repo, 'tag', 'v1.0.0')
    git(repo, 'switch', '--orphan', 'guavajam')
    (repo / 'content').mkdir()
    manuscript = repo / 'content/manuscript.md'
    manuscript.write_text('Documentation: https://assets.example.test/sha256/' + DIGEST + '.svg\n')
    first = commit(repo, 'First edition shape')
    asset_blob = git(repo, 'rev-parse', first + ':content/manuscript.md')
    manuscript.write_text('Later documentation no longer embeds the image.\n')
    second = commit(repo, 'Second edition shape')
    git(repo, 'switch', '-qc', 'draft')
    manuscript.write_text('Unaccepted draft.\n')
    draft = commit(repo, 'Draft')
    git(repo, 'switch', 'guavajam')
    old = clone(root, repo, 'old.git', 'main')
    new = clone(root, repo, 'new.git', 'guavajam')
    check('baseline index clone selects software main, not publication', has(old, software) and not has(old, second))
    check('proposed fresh clone fetches only publication ancestry', has(new, first) and has(new, second) and not has(new, software) and not has(new, draft))
    check('fresh clone excludes software release tags', not git(new, 'tag', '-l'))
    check('fresh clone has no software checkout', not (new / 'content').exists())
    # Preserve the old checkpoint while migrating a standalone work's main ref.
    legacy = clone(root, repo, 'legacy.git', 'guavajam')
    git(legacy, 'update-ref', MAIN, second)
    git(legacy, 'symbolic-ref', 'HEAD', MAIN)
    git(legacy, 'update-ref', '-d', REF)
    consumer = clone(root, legacy, 'legacy-cache.git', 'main')
    before = chain(consumer, MAIN)
    git(legacy, 'update-ref', REF, second)
    git(consumer, 'fetch', '--atomic', '--no-tags', '--no-recurse-submodules', 'origin', REF + ':' + REF)
    check('migration in an existing cache keeps all exact revisions', before == chain(consumer, REF) and git(consumer, 'rev-parse', REF) == second)
    # Missing publication branch must fail, even when an old valid cache exists.
    git(legacy, 'update-ref', '-d', REF)
    check('missing remote ref rejects fetch despite cached accepted tip', git(consumer, 'fetch', '--atomic', '--no-tags', 'origin', REF + ':' + REF, expect=False) != 0 and git(consumer, 'rev-parse', REF) == second)
    check('missing ref rejects first clone without main fallback', git(root, 'clone', '--bare', '--single-branch', '--branch', 'guavajam', '--no-tags', legacy.as_uri(), root / 'missing.git', expect=False) != 0)
    # A Git fast-forward can demote an accepted tip to a second parent.
    tree = git(repo, 'rev-parse', second + '^{tree}')
    alternative = git(repo, 'commit-tree', tree, '-p', first, '-m', 'Alternative first parent')
    demoted = git(repo, 'commit-tree', tree, '-p', alternative, '-p', second, '-m', 'Demoted accepted tip')
    git(repo, 'switch', 'main'); git(repo, 'update-ref', REF, demoted)
    git(new, 'fetch', '--atomic', '--no-tags', 'origin', REF + ':' + REF)
    check('graph fast-forward alone permits first-parent demotion', git(new, 'merge-base', '--is-ancestor', second, demoted, expect=False) == 0 and second not in chain(new, REF))
    # Current retained_assets scans full main history + every other tip tree.
    current = objects(repo, software) | snapshot_objects(repo, demoted) | snapshot_objects(repo, draft)
    proposed = objects(repo, demoted) | snapshot_objects(repo, software) | snapshot_objects(repo, draft)
    check('baseline retention roots omit removed historical publication asset blob', asset_blob not in current)
    check('publication ancestry retains removed historical asset blob', asset_blob in proposed)
    # An exact source bundle preserves *all* reachable parents, not first parent only.
    mixed = git(repo, 'commit-tree', tree, '-p', second, '-p', software, '-m', 'Unrelated software merge')
    check('mixed ancestry leaks software even with identical publication tree', software in objects(repo, mixed) and git(repo, 'rev-parse', mixed + '^{tree}') == tree)
    check('software tag stays bound to original commit', git(repo, 'rev-parse', 'v1.0.0') == software)
    print('RESULT: 12/12 Git transport/retention-shape checks passed; no package, signature, CI or provider qualification')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(prefix='guavajam-ref-transport-') as tmp:
        probe(Path(tmp))
