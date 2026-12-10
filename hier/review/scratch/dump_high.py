import json
import sys
from pathlib import Path

REP = Path(__file__).resolve().parents[2] / "out" / "report"
sev = sys.argv[1] if len(sys.argv) > 1 else "high"
out = []
for f in ("final_bylaw_findings.json", "final_scale_findings.json", "final_lawgroup_findings.json"):
    for x in json.loads((REP / f).read_text(encoding="utf-8")):
        if x.get("severity") == sev:
            out.append(f"{x['key']} | {x['bylaw']} | {(x.get('title') or '')[:60]} | {str(x.get('bylaw_provision'))[:30]} | "
                       f"{x.get('confidence')} | {(x.get('one_line') or '')[:260]}")
p = Path(__file__).parent / f"dump_{sev}.txt"
p.write_text("\n".join(out), encoding="utf-8")
print(len(out), p)
