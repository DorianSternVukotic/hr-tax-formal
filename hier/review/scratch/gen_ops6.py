"""Round 6: build docs-update ops from allf6_plan.json. Usage: gen_ops6.py <table ids, e.g. .853,.10986>
Prints compact JSON ops (insert after predecessor row) and the row count on stderr."""
import json
import sys
from pathlib import Path

H = Path(__file__).parent
plan = json.loads((H / "allf6_plan.json").read_text(encoding="utf-8"))
want = set(sys.argv[1].split(","))


def cell(t):
    para = {"type": "paragraph"}
    if t:
        para["content"] = [{"type": "text", "text": t}]
    return {"type": "cell", "content": [para]}


ops, n = [], 0
for g in plan:
    if g["table"] not in want:
        continue
    assert g["after"], g
    ops.append({"op": "insert", "target": {"kind": "blocks", "ids": [g["after"]]}, "side": "after",
                "source": {"as": "blocks", "from": {"kind": "inline", "content": [
                    {"type": "row", "content": [cell(c) for c in r]} for r in g["rows"]]}}})
    n += len(g["rows"])
print(json.dumps({"ops": ops}, ensure_ascii=False, separators=(",", ":")))
print("rows", n, file=sys.stderr)
