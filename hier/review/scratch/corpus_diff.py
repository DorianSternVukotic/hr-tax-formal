"""Compare two builds of sweep/corpus: per-law instruction statuses and the text of every version file.

  python -I -X utf8 hier/review/scratch/corpus_diff.py <old corpus dir> [<new corpus dir>]
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
old_dir = Path(sys.argv[1])
new_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "sweep" / "corpus"


def status(d: Path) -> Counter:
    f = d / "log.json"
    return Counter(r["status"] for r in json.loads(f.read_text(encoding="utf-8"))) if f.exists() else Counter()


def arts(f: Path) -> dict:
    v = json.loads(f.read_text(encoding="utf-8"))
    return {a["num"]: (a["heading"], a["chapter"], tuple(a["paras"])) for a in v["articles"]}


tot_old = tot_new = 0
for nd in sorted(p for p in new_dir.iterdir() if p.is_dir()):
    od = old_dir / nd.name
    if not od.exists():
        print("NEW LAW", nd.name)
        continue
    so, sn = status(od), status(nd)
    sh_o, sh_n = so["failed"] + so["unparsed"], sn["failed"] + sn["unparsed"]
    tot_old += sh_o
    tot_new += sh_n
    vo = {f.name for f in (od / "versions").glob("*.json")}
    vn = {f.name for f in (nd / "versions").glob("*.json")}
    changed = []
    for name in sorted(vo & vn):
        a, b = arts(od / "versions" / name), arts(nd / "versions" / name)
        diff = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
        if diff:
            changed.append(f"{name[:-5]}: {', '.join(diff[:12])}{' …' if len(diff) > 12 else ''}")
    if sh_o != sh_n or so != sn or vo != vn or changed:
        print(f"{nd.name}: shaky {sh_o} -> {sh_n}; statuses {dict(so - sn)} -> {dict(sn - so)}")
        if vo != vn:
            print(f"    versions removed {sorted(vo - vn)} added {sorted(vn - vo)}")
        for c in changed[-3:]:
            print("    changed", c)
print(f"TOTAL shaky {tot_old} -> {tot_new}")
