"""All confirmed high-severity bylaw findings, one line each, to hier/out/report/high_findings.md.
Usage: python -I -X utf8 hier/review/scratch/high_list.py
"""
import json
from pathlib import Path

R = Path(__file__).resolve().parents[2] / "out" / "report"
rows = []
for f in ("final_bylaw_findings.json", "final_scale_findings.json"):
    rows += [x for x in json.loads((R / f).read_text(encoding="utf-8")) if x.get("severity") == "high"]
rows.sort(key=lambda r: r["bylaw"])
L = ["# High-severity confirmed bylaw findings", "",
     f"{len(rows)} findings in {len({r['bylaw'] for r in rows})} bylaws. Quotes and full reasons: appendix_A_bylaws.md "
     "(search for the key). Confidence: sigurno = the text shows it; argument = a serious argument; pitanje = open question.",
     "", "| Key | NN | Bylaw | Provision | Confidence | Finding |", "|---|---|---|---|---|---|"]
for r in rows:
    prov = (r.get("bylaw_provision") or "").split(" (")[0]
    cells = [r["key"], r["bylaw"], r.get("title") or "", prov, r.get("confidence") or "", (r.get("one_line") or "").strip()]
    L.append("| " + " | ".join(c.replace("|", "/") for c in cells) + " |")
(R / "high_findings.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print(len(rows), "rows ->", R / "high_findings.md")
