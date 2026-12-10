"""Build docs-update ops inserting the new All-findings rows after their predecessor rows.
Usage: gen_ops.py <chunk prefixes, e.g. 00,01,02> [--skip KEY,KEY]  -> prints compact JSON ops"""
import json
import sys
from pathlib import Path

H = Path(__file__).parent
P = "me2ay5kkxac"
ids = json.loads((H / "allf_ids.json").read_text(encoding="utf-8"))
keys, heads = ids["keys"], ids["heads"]
TABLES = {"00": ".853", "01": ".10986", "02": ".21049", "03": ".28558", "04": ".42867",
          "05": ".44537", "06": ".68081", "07": ".84341", "08": ".100233", "09": ".113150"}
pref = sys.argv[1].split(",")
skip = set(sys.argv[3].split(",")) if len(sys.argv) > 3 and sys.argv[2] == "--skip" else set()


def rows(f):
    return [[c.strip() for c in l.strip()[1:-1].split(" | ")] for l in Path(f).read_text(encoding="utf-8").splitlines()
            if l.startswith("| ") and not l.startswith("| ---") and not l.startswith("| Key")]


def cell(t):
    return {"type": "cell", "content": [{"type": "paragraph", "content": [{"type": "text", "text": t}]}]}


ops, n = [], 0
for f in sorted((H / "allf").glob("*.md")):
    pre = f.name[:2]
    if pre not in pref:
        continue
    tid = TABLES[pre]
    old = {r[0] for r in rows(H / "allf_prev" / f.name)}
    anchor, group = heads[tid], []

    def flush():
        global n
        if group:
            assert anchor, ("no anchor for", group[0][0])
            ops.append({"op": "insert", "target": {"kind": "blocks", "ids": [P + anchor]}, "side": "after",
                        "source": {"as": "blocks", "from": {"kind": "inline", "content": [
                            {"type": "row", "content": [cell(c) for c in r]} for r in group]}}})
            n += len(group)
    for r in rows(f):
        if r[0] in old:
            flush()
            group = []
            k = keys.get(r[0])
            assert k is None or k[0] == tid, (r[0], k, tid)
            anchor = k[1] if k else None
        elif r[0] not in skip:
            assert len(r) == 5, r
            group.append(r)
    flush()
print(json.dumps(ops, ensure_ascii=False, separators=(",", ":")))
print("rows", n, file=sys.stderr)
