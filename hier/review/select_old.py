"""Random stratum of OLDER bylaws (published before 2015) that appear to be in force, for the projection the
2015+ random stratum does not cover. Same filter as select_scale.py / recount_population.py, plus: not already
picked, published before 2015. Rows get stratum "random_old"; batches S30.. are appended.

Output: hier/review/old_bylaws.json (the sample, select_scale row format),
        appends to hier/review/scale_bylaws.json and hier/review/scale_batches.json
Usage:  NN_OFFLINE=1 python -I -X utf8 hier/review/select_old.py [N=30]
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import select_scale as S  # noqa: E402

C, nn, parse = S.C, S.nn, S.parse


def main(n: int) -> None:
    if (HERE / "old_bylaws.json").exists():
        sys.exit("old_bylaws.json exists; not redrawing")
    cat = json.loads((C.OUT / "bylaws.json").read_text(encoding="utf-8"))
    live = {l["slug"] for l in C.in_force_laws()}
    pilot = {b["eli"] for b in json.loads((HERE / "pilot_bylaws.json").read_text(encoding="utf-8"))}
    sample = json.loads((HERE / "scale_bylaws.json").read_text(encoding="utf-8"))
    picked = {r["eli"] for r in sample} | pilot
    rows = []
    for c in cat:
        if c["role"] != "base" or c["status"] != "in_force?" or c["eli"] in picked:
            continue
        if c["published"][:4] >= "2015":
            continue
        if not c["title"].lower().startswith(("pravilnik", "uredba", "naredba", "naputak", "pravila", "odluka")):
            continue
        if S.spent(c["title"]):
            continue
        laws = sorted({b.get("law_slug") for b in c.get("basis", []) if b.get("law_slug") in live})
        if not laws:
            continue
        try:
            act = parse.parse_act(nn.html(c["eli"]), c["eli"])
        except FileNotFoundError:
            continue
        text = " ".join(p for a in act["articles"] for p in a["paras"])
        if len(text) < 1500:
            continue
        rows.append({"eli": c["eli"], "title": c["title"], "issuer": c.get("issuer"), "published": c["published"],
                     "laws": laws, "chars": len(text), "basis": c.get("basis", []), "basis_raw": c.get("basis_raw"),
                     "stratum": "random_old"})
    rows.sort(key=lambda r: r["eli"])
    pick = random.Random(20261205).sample(rows, min(n, len(rows)))
    print(len(rows), "eligible older bylaws;", len(pick), "picked")
    (HERE / "old_bylaws.json").write_text(json.dumps(pick, ensure_ascii=False, indent=1), encoding="utf-8")
    batches = json.loads((HERE / "scale_batches.json").read_text(encoding="utf-8"))
    first = len(batches)
    new = [[r["eli"] for r in pick[i:i + 5]] for i in range(0, len(pick), 5)]
    (HERE / "scale_batches.json").write_text(json.dumps(batches + new, ensure_ascii=False, indent=1), encoding="utf-8")
    (HERE / "scale_bylaws.json").write_text(json.dumps(sample + pick, ensure_ascii=False, indent=1), encoding="utf-8")
    for i, b in enumerate(new):
        print(f"S{first + i}: {', '.join(b)}")
    for r in pick:
        print(f"  {r['eli']:14} {r['published']} {r['title'][:90]}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 30)
