"""Print the filing rules of 2026/52/652 and Zakon o poljoprivredi čl. 8.a (as added/changed by NN 152/2024),
for building one adjudication row (J_G01q). Usage: NN_OFFLINE=1 python -I -X utf8 hier/review/scratch/q652.py"""
import json
import re
import sys

sys.path[:0] = ["ingest", "hier", "sweep", "audit"]
import nn  # noqa: E402
import parse  # noqa: E402

act = parse.parse_act(nn.html("2026/52/652"), "2026/52/652")
for a in act["articles"]:
    txt = " ".join(a["paras"])
    if re.search(r"elektroni|AGRONET|NIAS|poštom|preporučen|isključivo", txt):
        print("== 652 čl.", a["num"], a.get("heading") or "")
        for i, p in enumerate(a["paras"], 1):
            print(f"  st.{i}: {p[:600]}")

idx = [json.loads(line) for line in open("data/nn_index.jsonl", encoding="utf-8")]
cands = [r for r in idx if r["eli"].startswith("2024/152/") and "poljoprivred" in r["title"].lower()]
for r in cands:
    print("\n##", r["eli"], r["title"][:120])
    h = nn.html(r["eli"])
    t = re.sub(r"<[^>]+>", " ", h)
    t = re.sub(r"\s+", " ", t)
    for m in re.finditer(r"8\.a", t):
        print("  ...", t[max(0, m.start() - 100): m.start() + 2500][:2600])
        break
