"""Round 7: print the update ops for the 13 new rows (allf vs allf_prev), anchored by predecessor row ids."""
import json
from pathlib import Path

H = Path(__file__).parent
P = "me2ay5kkxac"
# new key -> (side, anchor row id)
ANCH = {
    "G55-17": ("before", ".219521"),
    "G56-21": ("after", ".902"), "G56-22": None,
    "G56-15": ("after", ".16346"), "G56-17": None,
    "G56-10": ("after", ".225457"), "G56-11": None,
    "G56-14": ("after", ".24845"),
    "G56-00": ("after", ".27516"), "G56-03": None,
    "G55-11": ("after", ".233563"),
    "G56-07": ("after", ".90973"),
    "G55-02": ("after", ".96968"),
}


def rows(d):
    out = {}
    for f in sorted((H / d).glob("*.md")):
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.startswith("| ") and not line.startswith("| ---") and not line.startswith("| Key") \
                    and not line.startswith("| Area"):
                out[line] = [c.strip() for c in line.strip()[1:-1].split(" | ")]
    return out


new, prev = rows("allf"), rows("allf_prev")
added = [r for l, r in new.items() if l not in prev]
assert len(added) == 13, len(added)
by = {r[0]: r for r in added}
assert set(by) == set(ANCH)


def cell(t):
    para = {"type": "paragraph"}
    if t:
        para["content"] = [{"type": "text", "text": t}]
    return {"type": "cell", "content": [para]}


groups = []
for k in ANCH:
    if ANCH[k]:
        groups.append((ANCH[k], [by[k]]))
    else:
        groups[-1][1].append(by[k])
ops = []
for (side, rid), rs in groups:
    ops.append({"op": "insert", "target": {"kind": "blocks", "ids": [P + rid]}, "side": side,
                "source": {"as": "blocks", "from": {"kind": "inline", "content": [
                    {"type": "row", "content": [cell(c) for c in r]} for r in rs]}}})
    assert all(len(r) == 5 for r in rs)
(H / "ops7.json").write_text(json.dumps({"ops": ops}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(len(ops), sum(len(g[1]) for g in groups))
