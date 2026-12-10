"""Choose the candidates to review by reading, and write evidence batches.

  python -I -X utf8 sweep/review_select.py [--size 30]

* every tier A candidate (full review: these are the reported findings);
* a random sample (fixed seed) of each tier B and tier C category, to estimate
  each detector's precision: up to 15 per B category and 8 per C category;
* every CIT misnamed-law and META candidate.
Writes sweep/review/batch_NNN.json and sweep/review/selection.json.
"""
from __future__ import annotations

import json
import random
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sweep"))
import packets as P  # noqa: E402


CITV: dict = {}


def load_cit_verified() -> None:
    """sweep/out/cit_verified.json: for each 'issue without an act of the law'
    citation, whether some act in that issue names the law (accounted)."""
    f = P.OUT / "cit_verified.json"
    if f.exists():
        for e in json.loads(f.read_text(encoding="utf-8")):
            k = (e["act"], e["where"], e["cited"])
            CITV.setdefault(k, set()).add(e["verdict"])


def category(c: dict) -> str:
    if c["kind"] == "REF":
        return f"{c['tier']} REF {c['status']}"
    ev = c.get("evidence") if isinstance(c.get("evidence"), dict) else {}
    sub = ev.get("type") or (c.get("auto_triage") or "")[:40]
    if c["kind"] == "CIT" and sub == "issue-without-act-of-law":
        v = CITV.get((c["act"], c.get("where"), ev.get("cited")), set())
        # 'B+' : reviewed in full, like tier A
        return "B+ CIT issue-without-act (no act in the issue names the law)" if "no-act-names-the-law" in v             else "C CIT issue-without-act (an act in the issue names the law)"
    return f"{c['tier']} {c['kind']} {sub}"


def main() -> None:
    a = sys.argv
    size = int(a[a.index("--size") + 1]) if "--size" in a else 30
    cands = json.loads((P.OUT / "candidates.json").read_text(encoding="utf-8"))
    load_cit_verified()
    cats: dict = defaultdict(list)
    for c in cands:
        cats[category(c)].append(c)
    rng = random.Random(20261203)
    sel, plan = [], {}
    for cat, cs in sorted(cats.items()):
        tier, kind = cat.split()[:2]
        if tier in ("A", "B+") or "misnamed-law" in cat or kind == "META" or "quote-closed-mid-insertion" in cat:
            pick = cs
        else:
            pick = rng.sample(cs, min(len(cs), 15 if tier == "B" else 8))
        plan[cat] = {"total": len(cs), "reviewed": len(pick), "full": len(pick) == len(cs)}
        sel += [dict(c, review_category=cat) for c in pick]
    sel.sort(key=lambda c: (c["review_category"], c["act"]))
    P.REVIEW.mkdir(parents=True, exist_ok=True)
    for f in P.REVIEW.glob("batch_*.json"):
        f.unlink()
    n = 0
    for i in range(0, len(sel), size):
        items = []
        for c in sel[i:i + size]:
            pk = P.packet(c)
            pk["review_category"] = c["review_category"]
            items.append(pk)
        (P.REVIEW / f"batch_{i // size + 1:03d}.json").write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
        n += 1
    (P.REVIEW / "selection.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(sel)} candidates in {n} batches")
    for k, v in plan.items():
        print(f"{v['reviewed']:5}/{v['total']:<5} {k}")


if __name__ == "__main__":
    main()
