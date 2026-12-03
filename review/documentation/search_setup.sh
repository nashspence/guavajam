#!/usr/bin/env bash
# Trusted review fixture. Candidate Markdown is never executed.
set -eu
# Supply an isolated exact-source worktree, new record/state directories, the
# mise executable directory and roots of the already verified base tool installs.
SOFTWARE="${SEARCH_SETUP_SOFTWARE:?Set an isolated reviewed source worktree}"
RECORD="${SEARCH_SETUP_RECORD:?Set a new evidence output directory}"
STATE="${SEARCH_SETUP_STATE:?Set a new isolated mise state directory}"
EXPECTED_REVISION="${SEARCH_SETUP_REVISION:?Set the exact reviewed software revision}"
MISE_BIN="${SEARCH_SETUP_MISE_BIN:?Set the directory containing mise}"
PYTHON_ROOT="${SEARCH_SETUP_PYTHON_ROOT:?Set the Python 3.12.12 install root}"
UV_ROOT="${SEARCH_SETUP_UV_ROOT:?Set the uv 0.11.24 install root}"
PANDOC_ROOT="${SEARCH_SETUP_PANDOC_ROOT:?Set the Pandoc 3.12.1 install root}"
mkdir "$RECORD" "$STATE"
export PATH="$MISE_BIN:/usr/bin:/bin"
export MISE_DATA_DIR="$STATE/data"
export MISE_CONFIG_DIR="$STATE/config"
export MISE_CACHE_DIR="$STATE/cache"
export MISE_STATE_DIR="$STATE/state"
export MISE_DISABLE_TOOLS=node
unset GUAVAJAM_SQLITE_WASM_DIR GUAVAJAM_REQUIRE_SEARCH
cd "$SOFTWARE"
test "$(git rev-parse HEAD)" = "$EXPECTED_REVISION"
test -z "$(git status --porcelain=v1)"
test ! -e node_modules

# Establish the already-installed Python generator baseline using exact known pins.
# No Node installation is linked into this isolated mise root.
mise trust "$SOFTWARE/mise.toml" > "$RECORD/base-trust.stdout" 2> "$RECORD/base-trust.stderr"
mise link python@3.12.12 "$PYTHON_ROOT" > "$RECORD/base-python.stdout" 2> "$RECORD/base-python.stderr"
mise link uv@0.11.24 "$UV_ROOT" > "$RECORD/base-uv.stdout" 2> "$RECORD/base-uv.stderr"
mise link pandoc@3.12.1 "$PANDOC_ROOT" > "$RECORD/base-pandoc.stdout" 2> "$RECORD/base-pandoc.stderr"
mise exec -- uv sync --locked --package guavajam --package a-guavajam-static-website-generator --no-dev > "$RECORD/base-generator.stdout" 2> "$RECORD/base-generator.stderr"
test ! -e "$MISE_DATA_DIR/installs/node/24.10.0"
"$SOFTWARE/.venv/bin/python" -c 'from a_guavajam_static_website_generator.search_index import _runtime_files; print(_runtime_files())' > "$RECORD/base-runtime.stdout" 2> "$RECORD/base-runtime.stderr"

record_cell() {
    local number="$1" command="$2"
    printf '%s\n' "$command" > "$RECORD/$number.command"
    set +e
    eval "$command" > "$RECORD/$number.stdout" 2> "$RECORD/$number.stderr"
    local outcome=$?
    set -e
    printf '%s\n' "$outcome" > "$RECORD/$number.status"
    if [ "$outcome" != 0 ]; then
        printf 'Fixture cell %s failed with status %s\n' "$number" "$outcome"
        cat "$RECORD/$number.stderr"
        exit "$outcome"
    fi
    printf 'Cell %s passed\n' "$number"
}

record_cell 01 'cd "$SOFTWARE"'
record_cell 02 'MISE_DISABLE_TOOLS= mise install node'
record_cell 03 'MISE_DISABLE_TOOLS= mise exec -- node --version'
record_cell 04 'MISE_DISABLE_TOOLS= mise exec -- npm ci --omit=dev --ignore-scripts --no-audit --no-fund'
record_cell 05 'export GUAVAJAM_SQLITE_WASM_DIR="$SOFTWARE/node_modules/@sqlite.org/sqlite-wasm/dist"'
record_cell 06 'ls "$GUAVAJAM_SQLITE_WASM_DIR/index.mjs" "$GUAVAJAM_SQLITE_WASM_DIR/sqlite3.wasm"'
record_cell 07 'export GUAVAJAM_REQUIRE_SEARCH=1'

# Native observation, beyond the reader's setup commands.
"$SOFTWARE/.venv/bin/python" - <<'PY' > "$RECORD/native-runtime.json"
import hashlib
import json
import os
from pathlib import Path
from a_guavajam_static_website_generator.search_index import _runtime_files
from guavajam.catalog import CatalogError
files = _runtime_files()
result = {
    'runtime_asset_count': len(files),
    'files': {name: {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'bytes': path.stat().st_size}
              for name, path in files.items()},
}
os.environ['GUAVAJAM_SQLITE_WASM_DIR'] = str(Path(os.environ['GUAVAJAM_SQLITE_WASM_DIR']) / 'missing')
try:
    _runtime_files()
except CatalogError as exc:
    result['missing_runtime_failure'] = str(exc)
else:
    raise AssertionError('Missing explicitly requested runtime did not fail')
print(json.dumps(result, indent=2))
PY
git status --porcelain=v1 > "$RECORD/software-status.txt"
git rev-parse HEAD > "$RECORD/software-revision.txt"
cat /etc/os-release > "$RECORD/os-release.txt"
printf 'SEARCH_SETUP_PASS\n'
