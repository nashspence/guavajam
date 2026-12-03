"""Compare exact shell input from native parsed GFM with the trusted review fixtures."""
from pathlib import Path
import re
import sys

from guavajam.supporting_gfm import load_gfm_record
from guavajam.source_ast import walk

work, fixtures = map(Path, sys.argv[1:])
for name, fixture in [
    ("guide-compose.md", "setup-cells.sh"),
    ("guide-software.md", "software-cells.sh"),
]:
    text = (fixtures / fixture).read_text()
    parts = re.split(r"^# cell ([a-z0-9-]+)\n", text, flags=re.M)
    expected = [parts[i+1].rstrip("\n") for i in range(1, len(parts), 2)]
    ast, *_ = load_gfm_record(work / "content/supporting" / name, root=work)
    found = [node["c"][1].rstrip("\n") for node in walk(ast["blocks"])
             if node["t"] == "CodeBlock" and node["c"][0][1] == ["sh"]]
    assert found == expected, f"review fixture differs from {name}"
    print(f"EXACT_CELLS {name} {len(found)}")
