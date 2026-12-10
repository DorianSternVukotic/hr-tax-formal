"""Blind calibration sample for the triage step: rows already decided by the Opus adjudicator, drawn from the
rows triage would see (medium findings of any confidence, high/pitanje), half confirmed, half rejected.
Writes lawgroup_triage/J_CAL1.json and J_CAL2.json (input rows only) and scratch/triage_cal_truth.json."""
import json
import random
from pathlib import Path

R = Path(__file__).resolve().parents[1]
adj, jrows = {}, {}
for f in sorted((R / "lawgroup_adjudicate").glob("out_G*.json")):
    for x in json.loads(f.read_text(encoding="utf-8")):
        adj[x["key"]] = x
for f in sorted((R / "lawgroup_adjudicate").glob("J_G*.json")):
    for x in json.loads(f.read_text(encoding="utf-8")):
        jrows[x["key"]] = x


def triaged(row):
    a = row.get("a") or {}
    return row.get("kind") == "single" and (a.get("severity") == "medium" or
                                            (a.get("severity") == "high" and a.get("confidence") == "pitanje"))


pool = [k for k, r in jrows.items() if triaged(r) and k in adj and adj[k]["verdict"] in ("CONFIRMED", "REJECTED")]
rng = random.Random(20261210)
conf = sorted(k for k in pool if adj[k]["verdict"] == "CONFIRMED")
rej = sorted(k for k in pool if adj[k]["verdict"] == "REJECTED")
pick = rng.sample(conf, 18) + rng.sample(rej, 18)
rng.shuffle(pick)
out = R / "lawgroup_triage"
out.mkdir(exist_ok=True)
strip = lambda r: {k: r[k] for k in ("key", "bylaw", "kind", "a") if k in r}
(out / "J_CAL1.json").write_text(json.dumps([strip(jrows[k]) for k in pick[:18]], ensure_ascii=False, indent=1), encoding="utf-8")
(out / "J_CAL2.json").write_text(json.dumps([strip(jrows[k]) for k in pick[18:]], ensure_ascii=False, indent=1), encoding="utf-8")
(R / "scratch" / "triage_cal_truth.json").write_text(json.dumps({k: adj[k]["verdict"] for k in pick}, indent=1), encoding="utf-8")
print("pool", len(pool), "confirmed", len(conf), "rejected", len(rej), "| sample", len(pick))
print("batches:", sorted({k.split('-')[0] for k in pick}))
