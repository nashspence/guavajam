"""Review-only orchestration of trusted cells; candidate Markdown is never executed."""
import re,sys
from pathlib import Path
root=Path(__file__).resolve().parent
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
def cells(name):
    p=re.split(r"^# cell ([a-z0-9-]+)\n",(root/name).read_text(),flags=re.M)
    assert p[0]==""
    return [(p[i],p[i+1].rstrip("\n")) for i in range(1,len(p),2)]
setup=cells("setup.sh")
software=cells("software.sh")
publication=cells("publication.sh")
def write(name,parts):
    (out/name).write_text("\n".join(parts)+"\n")
    (out/name).chmod(0o644)
# Shell variables must survive each invocation. Redirect a brace group, not a
# subprocess; the exit-status assertion and stream recording live here.
header=r"""
set -euo pipefail
CAPTURE=$(mktemp -d)
report() {
    printf '\n@@CELL|%s|%s|stdout\n' "$1" "$2"
    cat "$CAPTURE/out"
    printf '\n@@CELL|%s|%s|stderr\n' "$1" "$2"
    cat "$CAPTURE/err"
    printf '\n@@END|%s\n' "$1"
    test "$2" -eq "$3"
}
"""
def invoke(name,cmd,expected=0):
    return "\n".join(["if {",cmd,'} >"$CAPTURE/out" 2>"$CAPTURE/err"; then',
                      "  status=0","else","  status=$?","fi",
                      f'report {name} "$status" {expected}'])
def nested(cmd,name):
    assert cmd.endswith("mise exec -- bash --noprofile --norc")
    return cmd+" /review/"+name
# The initial and resumed Bash sessions are supplied by the container driver.
first=[header]
checks=[]
for name,cmd in setup:
    if name=="open-shell":
        continue
    if name.startswith("check-guavajam"):
        checks.append((name,cmd));continue
    if cmd=="mise exec -- bash --noprofile --norc":
        first.append(nested(cmd,"journey.sh"));continue
    first.append(invoke("setup-"+name,cmd))
    if name=="choose-code":
        first.append('[[ "$CODE" =~ ^[0-9a-f]{40}$ ]]')
    if name=="check-code":
        first.append('test "$(git rev-parse HEAD)" = "$CODE"')
first.append('printf "%s\\n%s\\n" "$SETUP" "$CODE" | env -i HOME="$HOME" USER="$USER" LOGNAME="$LOGNAME" PATH=/usr/local/bin:/usr/bin:/bin bash --noprofile --norc /review/resume.sh')
write("entry.sh",first)
journey=[header]+[invoke("setup-"+name,cmd) for name,cmd in checks]
for name,cmd in publication:
    journey.append(invoke("pub-"+name,cmd,1 if name=="rollback" else 0))
journey += [
    'python - "$CATALOG" "$LAB/citation.json" "$REV" "$NEXT" "$LAB/retained-copy.json" <<'+"'PY'",
    "import json,sys",
    "from pathlib import Path",
    "catalog,citation=(json.loads(Path(p).read_bytes()) for p in sys.argv[1:3])",
    "assert [e['revision'] for e in catalog['editions']]==sys.argv[3:5]",
    "assert catalog['tip']==sys.argv[4]",
    "assert citation['citation']['revision']==sys.argv[3]",
    "assert citation['citation']['anchor']=='observation'",
    "assert citation['assets_verified'] is False",
    "assert Path(sys.argv[1]).read_bytes()==Path(sys.argv[5]).read_bytes()",
    "print('FULL_JOURNEY_PASS')",
    "PY"
]
write("journey.sh",journey)
resume=[header]
optional=[header]
in_optional=False
for name,cmd in software:
    if name=="resume-shell":
        continue
    if cmd=="mise exec -- bash --noprofile --norc":
        resume.append('test "$(git rev-parse HEAD)" = "$CODE"')
        resume.append(nested(cmd,"optional.sh"));in_optional=True
        continue
    (optional if in_optional else resume).append(invoke("software-"+name,cmd))
optional+=["command -v guavajam","echo RESUME_PASS"]
write("resume.sh",resume);write("optional.sh",optional)
