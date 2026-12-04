"""Generate POSIX exercise scripts from independently selected trusted fixtures, never from documentation."""
import ast
import json
from pathlib import Path
import re
import subprocess
import sys

ORIGINAL = 'd8321028d9aece0b2200bde485f8e853b3566947'
SOFTWARE = 'cb50a09ca979a1f5bf100dc72b711cde63d004d0'
RECORD = '2967eeeb613671234b16c9d7c74fd2392085ab65'
TARGET = Path(sys.argv[1])
TARGET.mkdir(parents=True, exist_ok=True)
HEADER = (Path(__file__).parent / 'header.sh').read_text()
inventory = []

def git_show(ref, path):
    return subprocess.check_output(['git', 'show', ref + ':' + path])

def historical(name):
    source = git_show(ORIGINAL, '.reference/experiments/numbered-repl/' + name).decode()
    parts = re.split(r'^# cell ([a-z0-9-]+)\n', source, flags=re.M)
    assert parts[0] == ''
    return [(parts[i], parts[i+1].rstrip('\n')) for i in range(1, len(parts), 2)]

def native_constants(file, names):
    tree = ast.parse(git_show(SOFTWARE, 'tests/repository/' + file))
    values = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in names:
                    values[target.id] = ast.literal_eval(node.value)
    assert set(values) == set(names)
    return values

def posix(command):
    command = re.sub(r"(?m)^read -r -p ('[^'\n]*') ([A-Za-z_][A-Za-z0-9_]*)$",
                     r"printf '%s' \1 >&2\nIFS= read -r \2", command)
    assert 'read -r -p' not in command
    return command

def step(prefix, name, command, expected=0):
    key = prefix + '-' + name
    assert not any(row['id'] == key for row in inventory), key
    inventory.append({'id': key, 'expected': expected})
    (TARGET / (key + '.sh')).write_text(posix(command) + '\n')
    return f'record {key} {expected}'

def driver(name, lines):
    (TARGET / (name + '.sh')).write_text(HEADER + '\n'.join(lines) + '\n')

setup, optional = historical('setup.sh'), historical('software.sh')
publication = historical('publication.sh')
assert git_show(SOFTWARE, 'tests/repository/first_work.sh') == git_show(ORIGINAL, '.reference/experiments/numbered-repl/publication.sh')
assert len(setup) == 58 and len(optional) == 24 and len(publication) == 50
install, journey, resume, tools = [], [], [], []
for name, cmd in setup:
    if name == 'open-shell':
        continue
    if name == 'environment-3':
        install.append(step('install', name, 'mise exec -- sh /review/journey.sh'))
    elif name.startswith('check-guavajam'):
        journey.append(step('install', name, cmd))
    else:
        install.append(step('install', name, cmd))
        if name == 'check-code':
            install.append('test "$(git rev-parse HEAD)" = "$CODE"')

journey.extend(step('publication', name, cmd, 1 if name == 'rollback' else 0)
               for name, cmd in publication)
journey.append("""python - "$WORK" "$SIGNERS" "$CATALOG" "$REV" "$NEXT" "$LAB/citation.json" "$LAB/retained-copy.json" <<'PY'
import json, sys
from pathlib import Path
work, signers, catalog, first, latest, citation, copy = sys.argv[1:]
data = json.loads(Path(catalog).read_text())
assert [item['revision'] for item in data['editions']] == [first, latest]
assert data['tip'] == latest
check = json.loads(Path(citation).read_text())
assert check['citation']['revision'] == first and check['citation']['anchor'] == 'observation'
assert Path(catalog).read_bytes() == Path(copy).read_bytes()
Path('/record/first-state.json').write_text(json.dumps(dict(work=work,signers=signers,first=first,latest=latest)))
print('POSIX_PUBLICATION_PASS')
PY""")
install.extend([
    """printf '%s\\n' "$SETUP" > /record/resume-resume-input-1.stdin""",
    """printf '%s\\n' "$CODE" > /record/resume-resume-input-2.stdin""",
    'env -i HOME="$HOME" USER="$USER" LOGNAME="$LOGNAME" PATH=/usr/local/bin:/usr/bin:/bin sh /review/resume.sh',
])
# The outer noninteractive shell and mise child have explicit script arguments.
# These are script-backed session transitions, not fabricated interactive prompts.
driver('install', install)
driver('journey', journey)
active = resume
for name, cmd in optional:
    if name == 'resume-shell':
        continue
    if name == 'resume-env-8':
        active.append('test "$(git rev-parse HEAD)" = "$CODE"')
        active.append(step('resume', name, 'mise exec -- sh /review/tools.sh'))
        active = tools
        continue
    active.append(step('resume' if active is resume else 'optional', name, cmd))

search = native_constants('workflow_search.py', ('COMMANDS','ANCHORS'))
tools.extend(step('search', name, cmd) for name, cmd in zip(search['ANCHORS'], search['COMMANDS']))
tools.extend([
    'test -s "$GUAVAJAM_SQLITE_WASM_DIR/index.mjs"',
    'test -s "$GUAVAJAM_SQLITE_WASM_DIR/sqlite3.wasm"',
    'export MISE_DISABLE_TOOLS=',
    "mise exec -- python /review/inputs.py first",
    "mise exec -- sh /review/reader.sh",
    "mise exec -- sh /review/site.sh",
    "mise exec -- sh /review/archive.sh",
    "mise exec -- sh /review/conversation.sh",
    'printf "POSIX_MINIMAL_JOURNEY_PASS\\n"',
])
driver('resume', resume)
driver('tools', tools)

fixtures = native_constants('workflow_publication.py', ('READER','SITE','ARCHIVE','SERVER'))
reader = [step('reader', name, cmd) for name, cmd in fixtures['READER']]
reader.append("""python - "$WORK" "$SIGNERS" "$CATALOG" "$REV" <<'PY'
import json, sys
from pathlib import Path
work, signers, catalog, revision = sys.argv[1:]
first = json.loads(Path('/record/first-state.json').read_text())
data = json.loads(Path(catalog).read_text())
assert [item['revision'] for item in data['editions']] == [first['first'], first['latest']]
assert revision == first['latest']
Path('/record/reader-state.json').write_text(json.dumps(dict(work=work,signers=signers,catalog=catalog,revision=revision)))
PY
python /review/inputs.py reader""")
driver('reader', reader)
site = [step('site', name, cmd) for name, cmd in fixtures['SITE']]
site.append("""test -s "$SITE/index.html"
test -s "$SITE/editions/$(python -c 'import json;print(json.load(open("/record/reader-state.json"))["revision"])')/read/search.html"
cp -R "$SITE" /record/generated-site
python - "$SITE" <<'PY'
import json,sys
from pathlib import Path
first=json.loads(Path('/record/first-state.json').read_text())
Path('/record/browser-input.json').write_text(json.dumps({'origin':'http://127.0.0.1:8000/','editions':[first['first'],first['latest']],'browser':'firefox','site':sys.argv[1]}))
PY""")
driver('site', site)
archive = [step('archive', name, cmd) for name, cmd in fixtures['ARCHIVE']]
archive.append("""python - "$ARCHIVE" "$REV" "$SIGNERS" <<'PY'
import json, subprocess, sys
from pathlib import Path
archive, rev, signers = sys.argv[1:]
work = Path(json.loads(Path('/record/reader-state.json').read_text())['work'])
hidden = work.with_name('source-unavailable')
work.rename(hidden)
try:
    cmd = ['guavajam','archive','check','--revision',rev,'--directory',archive,'--ssh-allowed-signers',signers]
    r = subprocess.run(cmd, cwd=Path(archive).parent, capture_output=True, text=True)
    Path('/record/isolation.json').write_text(json.dumps(dict(command=cmd,exit_code=r.returncode,stdout=r.stdout,stderr=r.stderr)))
    assert r.returncode == 0
finally:
    hidden.rename(work)
PY""")
driver('archive', archive)
conv = native_constants('workflow_conversations.py', ('CELLS',))['CELLS']
conversation = [step('conversation', name, cmd) for name, cmd in conv]
conversation.append("""python - "$REVIEW" <<'PY'
from pathlib import Path
import json,sys
root=Path(sys.argv[1]); current=root/'review.md'; earlier=root/'earlier.md'
assert 'Regenerated answer.' in current.read_text() and 'Original answer.' not in current.read_text()
assert 'Original answer.' in earlier.read_text() and 'Regenerated answer.' not in earlier.read_text()
for file in (current, earlier):
    text=file.read_text()
    assert file.stat().st_mode & 0o777 == 0o600
    assert 'SYNTHETIC HIDDEN CONTEXT' not in text and 'SYNTHETIC TOOL OUTPUT' not in text
    assert 'data-guavajam-speaker="assistant"' in text
    Path('/record/'+file.name).write_bytes(file.read_bytes())
PY""")
driver('conversation', conversation)
(TARGET/'archive.zip').write_bytes(git_show(RECORD, 'review/workflows/conversations/captures/happy.zip'))
(TARGET/'inventory.json').write_text(json.dumps(inventory, indent=2)+'\n')
(TARGET/'inputs.py').write_text("""import json,sys
from pathlib import Path
root=Path('/record')
def supply(name,*values):
    (root/(name+'.stdin')).write_text(''.join(value+'\\n' for value in values))
if sys.argv[1]=='first':
    first=json.loads((root/'first-state.json').read_text())
    supply('reader-clone',first['work'],first['signers'])
    supply('conversation-list','/review/archive.zip')
    supply('conversation-extract','12345678-1234-1234-1234-123456789abc')
    supply('conversation-earlier-branch','a1')
else:
    reader=json.loads((root/'reader-state.json').read_text())
    supply('site-site-example',reader['work'],reader['signers'],'refs/remotes/origin/guavajam',reader['catalog'])
    supply('archive-export',reader['work'],reader['revision'],reader['signers'])
""".replace("value+'\\n'", "value+'\\\\n'"))
print(f'Prepared {len(inventory)} command entries from trusted fixtures.')
