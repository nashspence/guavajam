"""Review-only checks on the actual GFM AST, with no new publication rule."""
from pathlib import Path
import re
import sys

from guavajam.supporting_gfm import load_gfm_record
from guavajam.source_ast import walk, plain_text

work, fixtures = map(Path, sys.argv[1:])
for name, fixture in [
    ("guide-compose.md", "setup-cells.sh"),
    ("guide-software.md", "software-cells.sh"),
]:
    text = (fixtures / fixture).read_text()
    parts = re.split(r"^# cell ([a-z0-9-]+)\n", text, flags=re.M)
    expected = [parts[i+1].rstrip("\n") for i in range(1, len(parts), 2)]
    ast, anchors, *_ = load_gfm_record(work / "content/supporting" / name, root=work)
    found = [n["c"][1].rstrip("\n") for n in walk(ast["blocks"])
             if n["t"] == "CodeBlock" and n["c"][0][1] == ["sh"]]
    assert found == expected, f"review fixture differs from {name}"
    blocks = ast["blocks"]
    reverse = {v:k for k,v in anchors.items()}
    inputs = quotes = silent = interactive = 0
    for i, node in enumerate(blocks):
        if node.get("t") != "CodeBlock" or node["c"][0][1] not in (["bash"], ["sh"]):
            continue
        inputs += 1
        result = blocks[i+1]
        if result["t"] == "BlockQuote":
            assert len(result["c"]) == 1 and result["c"][0]["t"] == "CodeBlock"
            assert result["c"][0]["c"][0][1] == ["text"]
            quotes += 1
        else:
            text = plain_text(result)
            assert result["t"] == "Para", (name, reverse[i], result)
            if text.startswith("No terminal output"):
                silent += 1
            else:
                assert text.startswith(("A new Bash prompt", "A fresh Bash prompt", "A second Bash prompt", "At the prompt")), (name, reverse[i], text)
                interactive += 1
    assert inputs == quotes + silent + interactive
    # All observed text fences in these two worked guides are quotations.
    assert sum(n["t"] == "CodeBlock" and n["c"][0][1] == ["text"] for n in walk(blocks)) == quotes
    print(f"OUTCOMES_PASS {name}: {inputs} inputs, {quotes} quoted outputs, {silent} silent, {interactive} interactive; exact setup cells={len(found)}")
