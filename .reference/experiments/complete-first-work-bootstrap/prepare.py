"""Review-only driver. Read fixed trusted fixtures; never execute candidate work."""
import json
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

setup = cells("setup-cells.sh")
software = cells("software-cells.sh")

def write(name, parts):
    (out / name).write_text("\n".join(parts) + "\n")
    (out / name).chmod(0o644)

# The container's entry shell is the documented clean Bash session.
assert setup["open-shell"] == "bash --noprofile --norc"
assert software["resume-shell"] == "bash --noprofile --norc"
# Noninteractive orchestration supplies the input that a human types and directs
# each child shell to its reviewed next cells, rather than opening a terminal.
shell = "mise exec -- bash --noprofile --norc"
def enter(body, script):
    assert body.endswith(shell)
    return body[:-len(shell)] + shell + " /review/" + script

setup_body = []
for anchor, body in setup.items():
    if anchor in {"open-shell", "check-guavajam"}:
        continue
    setup_body.append(f"printf '\\n--- {anchor} ---\\n'")
    setup_body.append(enter(body, "journey.sh") if anchor == "environment" else body)
setup_body += [
    'printf "\\n--- resume after closing the tool shell ---\\n"',
    'printf "%s\\n%s\\n" "$SETUP" "$CODE" | env -i HOME="$HOME" USER="$USER" LOGNAME="$LOGNAME" PATH=/usr/local/bin:/usr/bin:/bin bash --noprofile --norc /review/resume.sh',
]
write("setup.sh", setup_body)

write("journey.sh", [
    "set -e -o pipefail",
    setup["check-guavajam"],
    'printf "\\n--- first-work fixture ---\\n"',
    'source "$SOFTWARE/tests/repository/first_work.sh"',
    'python - "$CATALOG" "$LAB/citation.json" "$REV" "$NEXT" <<\\x27PY\\x27'.replace("\\x27", "'"),
    "import json, sys",
    "from pathlib import Path",
    "catalog, citation = (json.loads(Path(p).read_bytes()) for p in sys.argv[1:3])",
    "assert [e['revision'] for e in catalog['editions']] == sys.argv[3:5]",
    "assert catalog['tip'] == sys.argv[4]",
    "assert citation['citation']['revision'] == sys.argv[3]",
    "assert citation['citation']['anchor'] == 'observation'",
    "assert citation['assets_verified'] is False",
    "print('FULL_JOURNEY_PASS: exact two editions and first citation')",
    "PY",
])

write("resume.sh", [software["resume-input"], enter(software["resume-env"], "optional.sh")])
write("optional.sh", [
    "set -e -o pipefail",
    setup["check-guavajam"],
    software["optional-cwd"],
    'printf "\\n--- optional generator ---\\n"',
    software["generator-command"], software["generator-check"],
    'printf "\\n--- optional extractor ---\\n"',
    software["extractor-command"], software["extractor-check"],
    'printf "\\n--- both consumers ---\\n"',
    software["both-command"], software["both-check"],
    "command -v guavajam",
    "printf '%s\\n' 'RESUME_PASS: restored tools and all selected optional entry points'",
])
