"""Recount the projection population after a catalogue rebuild, with the same filter as select_scale.py
(in-force base bylaws of the listed kinds, not spent, text >= 1500 chars, resting on a law in force, not in the pilot).
The sample itself is not redrawn. Also reports sampled bylaws the new catalogue no longer holds in force.

Output: hier/review/scale_population.json (old values kept under "v1")
Usage:  NN_OFFLINE=1 python -I -X utf8 hier/review/recount_population.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import select_scale as S  # noqa: E402

C, nn, parse = S.C, S.nn, S.parse


def main() -> None:
    cat = json.loads((C.OUT / "bylaws.json").read_text(encoding="utf-8"))
    status = {c["eli"]: c["status"] for c in cat}
    live = {l["slug"] for l in C.in_force_laws()}
    pilot = {b["eli"] for b in json.loads((HERE / "pilot_bylaws.json").read_text(encoding="utf-8"))}
    sample = json.loads((HERE / "scale_bylaws.json").read_text(encoding="utf-8"))
    picked = {r["eli"] for r in sample}
    scored = with_law = pre2015 = 0
    in_pop = set()
    for c in cat:
        if c["role"] != "base" or c["status"] != "in_force?" or c["eli"] in pilot:
            continue
        if not c["title"].lower().startswith(("pravilnik", "uredba", "naredba", "naputak", "pravila", "odluka")):
            continue
        if S.spent(c["title"]):
            continue
        try:
            act = parse.parse_act(nn.html(c["eli"]), c["eli"])
        except FileNotFoundError:
            continue
        if len(" ".join(p for a in act["articles"] for p in a["paras"])) < 1500:
            continue
        scored += 1
        if any(b.get("law_slug") in live for b in c.get("basis", [])):
            with_law += 1
            in_pop.add(c["eli"])
            pre2015 += c["published"][:4] < "2015"
    risk_in = sum(1 for r in sample if r["stratum"] == "risk" and r["eli"] in in_pop)
    old = json.loads((HERE / "scale_population.json").read_text(encoding="utf-8"))
    old.pop("v1", None)
    out = {"scored": scored, "with_law": with_law, "risk": risk_in, "with_law_pre2015": pre2015,
           "random_sample_pre2015": sum(r["stratum"] == "random" and r["published"][:4] < "2015" for r in sample), "random": sum(r["stratum"] == "random" for r in sample),
           "v1": old,
           "sample_no_longer_in_force": {r["eli"]: status.get(r["eli"]) for r in sample if status.get(r["eli"]) != "in_force?"},
           "sample_outside_population": sorted(e for e in picked if e not in in_pop)}
    (HERE / "scale_population.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items()}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
