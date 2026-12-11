"""Count failed/unparsed consolidation instructions per law (what make_shaky.py lists).

  python -I -X utf8 hier/review/scratch/shaky_counts.py slug [slug ...]
"""
import json
import sys
from collections import Counter
from pathlib import Path

CORPUS = Path(__file__).resolve().parents[3] / "sweep" / "corpus"

for slug in sys.argv[1:]:
    log = json.loads((CORPUS / slug / "log.json").read_text(encoding="utf-8"))
    c = Counter(r["status"] for r in log)
    print(f"{slug}: shaky={c['failed'] + c['unparsed']} {dict(sorted(c.items()))}")
    for r in log:
        if r["status"] in ("failed", "unparsed"):
            print(f"   {r['amend']} čl.{r['amend_art']} {r['status']}: {r.get('why', '')[:90]} | {r['text'][:110]}")
