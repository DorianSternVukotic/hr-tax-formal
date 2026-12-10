import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
rows = {r["eli"]: r for r in json.loads((HERE / "lawgroup_bylaws.json").read_text(encoding="utf-8"))}
new = {e for e, r in rows.items() if not r.get("calibration")}
cal = set(rows) - new
adj = {}
for f in sorted((HERE / "lawgroup_adjudicate").glob("out_G*.json")):
    for x in json.loads(f.read_text(encoding="utf-8")):
        adj[x["key"]] = x
lapse = {k: a for k, a in adj.items() if a.get("status")}
find = {k: a for k, a in adj.items() if not a.get("status")}
print("findings adjudicated", Counter(a["verdict"] for a in find.values()))
print("lapse rows", Counter((a["verdict"], a.get("status")) for a in lapse.values()))
lapsed = {a["bylaw"] for a in lapse.values() if a["verdict"] == "CONFIRMED" and a.get("status") != "in_force"}
print("lapsed new", len(lapsed & new), "lapsed cal", len(lapsed & cal), sorted(lapsed & cal))
for k, a in find.items():
    if a["verdict"] == "REJECTED" and "laps" in (a.get("reason") or "").lower()[:200]:
        print("rejected-as-lapsed?", k, a["bylaw"], (a.get("reason") or "")[:120])
conf = [dict(a, key=k) for k, a in find.items() if a["verdict"] == "CONFIRMED"]
print("confirmed by sev all", Counter(a.get("severity") for a in conf))
print("new in force reviewed", len(new - lapsed))
print("\nHIGH on new bylaws:")
for a in conf:
    if a["bylaw"] in new and a.get("severity") == "high":
        r = rows[a["bylaw"]]
        print(f" {a['key']} {a['bylaw']} | {str(r.get('title'))[:70]} | {str(a.get('bylaw_provision'))[:30]} | {(a.get('one_line') or '')[:170]}")
print("\nMEDIUM on new bylaws:")
for a in conf:
    if a["bylaw"] in new and a.get("severity") == "medium":
        print(f" {a['key']} {a['bylaw']} | {(a.get('one_line') or '')[:150]}")
