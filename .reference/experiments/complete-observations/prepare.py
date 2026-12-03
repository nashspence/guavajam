"""Execute the trusted review fixtures with per-cell observations.

Candidate source is inert. The test supplies prompts and noninteractive child
shells, and implements strict/expected-failure handling outside the guide.
"""
from pathlib import Path
import re
import sys

root = Path(__file__).resolve().parent
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)

def cells(name):
    parts = re.split(r"^# cell ([a-z0-9-]+)\n", (root / name).read_text(), flags=re.M)
    assert not parts[0]
    return {parts[i]: parts[i+1].rstrip("\n") for i in range(1, len(parts), 2)}

def write(name, parts):
    (out / name).write_text("\n".join(parts) + "\n")
    (out / name).chmod(0o644)

def marker(anchor):
    return f"printf '\\n--- CELL {anchor} ---\\n'"

setup = cells("setup-cells.sh")
software = cells("software-cells.sh")
publication = cells("publication-cells.sh")
assert setup["open-shell"] == software["resume-shell"] == "bash --noprofile --norc"
shell = "mise exec -- bash --noprofile --norc"
def enter(body, script):
    assert body.endswith(shell)
    return body[:-len(shell)] + shell + " /review/" + script

setup_body = ["set -euo pipefail"]
for anchor, body in setup.items():
    if anchor in {"open-shell", "check-guavajam"}:
        continue
    setup_body += [marker(anchor), enter(body, "journey.sh") if anchor == "environment" else body]
    if anchor == "choose-code":
        setup_body.append('[[ "$CODE" =~ ^[0-9a-f]{40}$ ]]')
    if anchor == "check-code":
        setup_body.append('test "$(git rev-parse HEAD)" = "$CODE"')
setup_body += [
    marker("resume-after-exit"),
    'printf "%s\\n%s\\n" "$SETUP" "$CODE" | env -i HOME="$HOME" USER="$USER" LOGNAME="$LOGNAME" PATH=/usr/local/bin:/usr/bin:/bin bash --noprofile --norc /review/resume.sh',
]
write("setup.sh", setup_body)

journey = ["set -euo pipefail", marker("check-guavajam"), setup["check-guavajam"]]
for anchor, body in publication.items():
    journey.append(marker("publication-" + anchor))
    if anchor == "rollback":
        journey.extend(["if", body, "then", '  echo "Unexpected acceptance of an earlier history" >&2', "  exit 1", "else", '  test "$?" -eq 1', "fi"])
    else:
        journey.append(body)
journey.extend([
    marker("test-assertions"),
    'python - "$CATALOG" "$LAB/citation.json" "$REV" "$NEXT" "$LAB/retained-copy.json" <<' + "'PY'",
    "import json, sys",
    "from pathlib import Path",
    "catalog, citation = (json.loads(Path(p).read_bytes()) for p in sys.argv[1:3])",
    "assert [e['revision'] for e in catalog['editions']] == sys.argv[3:5]",
    "assert catalog['tip'] == sys.argv[4]",
    "assert citation['citation']['revision'] == sys.argv[3]",
    "assert citation['citation']['anchor'] == 'observation'",
    "assert citation['assets_verified'] is False",
    "assert Path(sys.argv[1]).read_bytes() == Path(sys.argv[5]).read_bytes()",
    "print('FULL_JOURNEY_PASS: exact two editions, first citation, unchanged checkpoint')",
    "PY",
])
write("journey.sh", journey)

write("resume.sh", ["set -euo pipefail", marker("resume-input"), software["resume-input"], 'test "$(git rev-parse HEAD)" = "$CODE"', marker("resume-env"), enter(software["resume-env"], "optional.sh")])
optional = ["set -euo pipefail", marker("resumed-tools"), setup["check-guavajam"]]
for anchor, body in software.items():
    if anchor in {"resume-shell", "resume-input", "resume-env"}:
        continue
    optional.extend([marker(anchor), body])
optional.extend([marker("resume-test-assertions"), "command -v guavajam", "printf '%s\\n' 'RESUME_PASS: restored tools and all selected optional entry points'"])
write("optional.sh", optional)
