import re, json
from pathlib import Path
H = Path(__file__).parent
exec(open(H/"verify_rows8.py", encoding="utf-8").read().split("bad =")[0])
bad = [k for k, v in src.items() if isinstance(k, str) and doc.get(k) != v]
new = {r[0] for g in json.load(open(H/"allf9_plan.json", encoding="utf-8")) for r in g["rows"]}
print(bad, [k for k in bad if k in new])
for k in bad[:3]:
    for a, b in zip(src[k], doc[k]):
        if a != b: print(k, repr(a[:200]), "|||", repr(b[:200]))
print(src["G62-01"]); print(doc["G62-01"])
