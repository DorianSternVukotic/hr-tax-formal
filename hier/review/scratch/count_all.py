import json
from collections import Counter
from pathlib import Path

REP = Path(__file__).resolve().parents[2] / "out" / "report"
for f in ("final_bylaw_findings.json", "final_scale_findings.json", "final_lawgroup_findings.json"):
    xs = json.loads((REP / f).read_text(encoding="utf-8"))
    print(f, len(xs), Counter(x.get("severity") for x in xs), "bylaws", len({x.get("bylaw") for x in xs}))
    print("  keys:", sorted(xs[0].keys()))
st = json.loads((REP / "stats.json").read_text(encoding="utf-8"))
print("stats keys:", list(st.keys()))
print(json.dumps(st.get("lawgroup_review"), ensure_ascii=False)[:2500])
