import json
import re
from collections import defaultdict
from pathlib import Path

T = json.loads((Path(__file__).resolve().parents[2] / "out" / "token_usage.json").read_text(encoding="utf-8"))
print({k: v for k, v in T.items() if k != "agents" and not isinstance(v, (list, dict))})
for k, v in T.items():
    if isinstance(v, dict) and k != "agents":
        print(k, json.dumps(v)[:400])
G = [
    ("Bylaw review and adjudication (pilot, scale, re-check)",
     r"^(Review pilot|Pilot review|Review batch [AB]|Adjudicat(e|ion) (pilot|batch|J)|Scale review|Adjudicate scale|Re-check|Blind re-check|Reconcile|Review pilot batch|Pilot)"),
    ("Law-grouped review (rounds 3-4): reviewers", r"^Law-group review"),
    ("Law-grouped review (rounds 3-4): adjudicators", r"^Adjudicate law-group"),
]
agg = defaultdict(lambda: [0, 0, 0])
other = defaultdict(lambda: [0, 0, 0])
for a in T.get("agents", []):
    d = a.get("description") or ""
    for name, rx in G:
        if re.search(rx, d):
            g = agg[name]
            break
    else:
        g = other[d[:40]]
    g[0] += 1
    g[1] += a["total"]
    g[2] += a["output_tokens"]
for k, v in agg.items():
    print(f"{k:60} {v[0]:4} {v[1]:>15,} {v[2]:>12,}")
print("--- other agents")
for k, v in sorted(other.items(), key=lambda kv: -kv[1][1])[:40]:
    print(f"{k:42} {v[0]:4} {v[1]:>15,} {v[2]:>12,}")
