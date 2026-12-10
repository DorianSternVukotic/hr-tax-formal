"""Apply hier/review/verdicts_h/resolve_missing.json to the verdict files it names (verdict, severity, and a
note appended to the reason). Idempotent: an item already carrying the note is skipped.
Usage: python -I -X utf8 hier/review/apply_resolve.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
R = json.loads((ROOT / "hier/review/verdicts_h/resolve_missing.json").read_text(encoding="utf-8"))
for r in R:
    f = r["file"].replace("\\", "/")
    f = ROOT / f[f.index("hier/"):]
    data = json.loads(f.read_text(encoding="utf-8"))
    hit = [x for x in data if (x.get("key") or x.get("id")) == r["key"]]
    if not hit:
        print("NOT FOUND", f, r["key"])
        continue
    x = hit[0]
    fld = "reason" if "reason" in x else "explanation"
    tag = "[Re-checked after the missing act was cached:"
    if tag in (x.get(fld) or ""):
        print("already applied", r["key"])
        continue
    x["verdict"] = r["new_verdict"]
    if r["new_verdict"] == "FALSE_POSITIVE":
        x["severity"] = None
    elif r["key"] == "S22-04" or not x.get("severity"):
        x["severity"] = r.get("severity")
    x[fld] = (x.get(fld) or "") + f" {tag} {r.get('quote_eli') or ''}. {r['reason']}]"
    f.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f.name, r["key"], r["old_verdict"], "->", x["verdict"], x.get("severity"))
