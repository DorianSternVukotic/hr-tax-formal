"""Rows whose status changed between two builds of a law: log_diff.py <old corpus dir> slug [slug ...]"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
old = Path(sys.argv[1])
for slug in sys.argv[2:]:
    a = json.loads((old / slug / "log.json").read_text(encoding="utf-8"))
    b = json.loads((ROOT / "sweep" / "corpus" / slug / "log.json").read_text(encoding="utf-8"))
    ka = {(r["amend"], r["amend_art"], r["text"][:200]): r for r in a}
    kb = {(r["amend"], r["amend_art"], r["text"][:200]): r for r in b}
    print(f"## {slug}: {len(a)} -> {len(b)} rows")
    for k in sorted(set(ka) | set(kb)):
        ra, rb = ka.get(k), kb.get(k)
        if ra and rb and (ra["status"], ra.get("eff")) == (rb["status"], rb.get("eff")):
            continue
        sa = f"{ra['status']}@{ra.get('eff')}" if ra else "-"
        sb = f"{rb['status']}@{rb.get('eff')}" if rb else "-"
        print(f"  {k[0]} čl.{k[1]} {sa} -> {sb} {(rb or ra).get('why', '')[:70]} | {k[2][:110]}")
