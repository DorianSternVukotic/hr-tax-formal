"""What is left of the in-force bylaw catalogue after the pilot and scale reviews, by reason it was outside
the review frame. Same filters as recount_population.py.
Usage: NN_OFFLINE=1 python -I -X utf8 hier/review/scratch/remaining.py
"""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import select_scale as S  # noqa: E402

C, nn, parse = S.C, S.nn, S.parse
KINDS = ("pravilnik", "uredba", "naredba", "naputak", "pravila", "odluka")

cat = json.loads((C.OUT / "bylaws.json").read_text(encoding="utf-8"))
live = {l["slug"] for l in C.in_force_laws()}
pilot = {b["eli"] for b in json.loads((HERE / "pilot_bylaws.json").read_text(encoding="utf-8"))}
sample = {r["eli"] for r in json.loads((HERE / "scale_bylaws.json").read_text(encoding="utf-8"))}
c = Counter()
kinds = Counter()
short_law = Counter()
nolaw = Counter()
for b in cat:
    if b["role"] != "base" or b["status"] != "in_force?":
        continue
    c["in_force_catalogue"] += 1
    if b["eli"] in pilot or b["eli"] in sample:
        c["reviewed_or_drawn"] += 1
        continue
    t = b["title"].lower()
    if not t.startswith(KINDS):
        c["other_kind"] += 1
        kinds[t.split()[0]] += 1
        continue
    if S.spent(b["title"]):
        c["spent_title"] += 1
        continue
    try:
        act = parse.parse_act(nn.html(b["eli"]), b["eli"])
    except FileNotFoundError:
        c["no_text"] += 1
        continue
    n = len(" ".join(p for a in act["articles"] for p in a["paras"]))
    has_law = any(x.get("law_slug") in live for x in b.get("basis", []))
    pre = b["published"][:4] < "2015"
    if n < 1500:
        c["short_text" + ("_with_law" if has_law else "_no_law")] += 1
        continue
    if has_law:
        c["frame_with_law_pre2015" if pre else "frame_with_law_2015plus"] += 1
    else:
        c["no_law_in_force"] += 1
        bas = b.get("basis", [])
        if not bas:
            nolaw["no basis parsed"] += 1
        elif any(x.get("law_slug") for x in bas):
            nolaw["basis law not in force (H2-like)"] += 1
        else:
            nolaw["basis cited but not resolved to a law"] += 1
print(json.dumps(c, indent=1))
print("no-law breakdown", json.dumps(nolaw, indent=1, ensure_ascii=False))
print("other kinds", kinds.most_common(15))
