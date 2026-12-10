"""Round 8: build update ops for the 44 new rows (allf vs allf_prev), anchored by predecessor row ids found via search.
Usage: gen_ops8.py  -> writes ops8_<table>.json per table, prints them."""
import json
import sys
from pathlib import Path

H = Path(__file__).parent
P = "me2ay5kkxac"
ANCH = {  # predecessor key -> row id (from search reads, rev 85)
    "G56-22": ".242042", "G09-14": ".9968", "S10-12": ".16346", "G10-04": ".19769", "S25-04": ".20712",
    "G10-01": ".21360", "G48-00": ".224001", "S23-17": ".22943", "G56-14": ".243686", "G40-25": ".208460",
    "G45-09": ".226601", "S26-09": ".29798", "S18-14": ".46561", "S05-28": ".74429", "S20-01": ".85650",
    "S07-16": ".89765", "S11-00": ".90060", "S15-07": ".92284", "S19-05": ".103714", "S26-10": ".103971",
    "S04-20": ".137759", "(header)": ".137166",
}
plan = json.loads((H / "allf6_plan.json").read_text(encoding="utf-8"))


def cell(t):
    para = {"type": "paragraph"}
    if t:
        para["content"] = [{"type": "text", "text": t}]
    return {"type": "cell", "content": [para]}


by_table = {}
n = 0
for g in plan:
    rid = ANCH[g["after_key"]]
    op = {"op": "insert", "target": {"kind": "blocks", "ids": [P + rid]}, "side": "after",
          "source": {"as": "blocks", "from": {"kind": "inline", "content": [
              {"type": "row", "content": [cell(c) for c in r]} for r in g["rows"]]}}}
    by_table.setdefault(g["table"], []).append(op)
    n += len(g["rows"])
    assert all(len(r) == 5 for r in g["rows"])
for t, ops in by_table.items():
    (H / f"ops8_{t.strip('.')}.json").write_text(json.dumps({"ops": ops}, ensure_ascii=False, separators=(",", ":")),
                                                 encoding="utf-8")
    print(t, len(ops), sum(len(o["source"]["from"]["content"]) for o in ops))
print("rows", n)
