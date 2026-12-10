"""Findings whose citing article the law itself has ended.

  python -I -X utf8 sweep/lapsed_check.py

Many laws of 2022 carry penal articles twice, in kuna and in euro, with a
clause such as 'Na dan uvođenja eura ... prestaju važiti članci 165. do 168.
ovoga Zakona.'  The consolidator does not apply such clauses (they are in the
law, not in an amending act), so the kuna articles stay in our versions.  This
lists every finding whose citing article is named in a clause of the same law
that ends it ('prestaje/prestaju važiti'), with the clause, for review.
Writes sweep/out/lapsed_check.json.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SW = ROOT / "sweep"
NUM = r"(\d+)\.?\s?([a-z])?(?![a-zčćšžđ\d])"


def nums_in(clause: str) -> set[str]:
    out: set[str] = set()
    for m in re.finditer(r"(\d+)\.?\s?([a-z])?\.?\s*(?:do|–|-)\s*(\d+)\.?\s?([a-z])?(?![a-zčćšžđ\d])", clause):
        lo, hi = int(m.group(1)), int(m.group(3))
        if 0 < hi - lo < 400:
            out |= {str(i) for i in range(lo, hi + 1)}
    for n, l in re.findall(NUM, clause):
        out.add(n + (l or ""))
    return out


def main() -> None:
    findings = json.loads((SW / "findings.json").read_text(encoding="utf-8"))
    cands = {c["cid"]: c for c in json.loads((SW / "out" / "candidates.json").read_text(encoding="utf-8"))}
    hits = []
    cache: dict = {}
    for f in findings:
        if f["live"] is not True:
            continue
        spec = f.get("cert") or {}
        c = cands.get(f.get("cid") or "", {})
        art = (spec.get("citing") or {}).get("art") or c.get("art")
        if not art:
            m = re.match(r"čl\.\s*(\d+\.?\s?[a-z]?)", f.get("where") or "")
            art = m.group(1) if m else None
        if not art:
            continue
        art = str(art).replace(".", "").replace(" ", "").lower()
        if f["act"] not in cache:
            vs = sorted((SW / "corpus" / f["act"] / "versions").glob("*.json"))
            cl = []
            if vs:
                for a in json.loads(vs[-1].read_text(encoding="utf-8"))["articles"]:
                    for p in a.get("paras", []):
                        for s in re.split(r"(?<=\.)\s+(?=[A-ZČĆŠŽĐ(])", p):
                            if re.search(r"prestaj\w*\s+važiti", s) and re.search(r"član", s) and not re.search(r"Zakon\w*\s+o\s|Zakon\w*\s*\(|»Narodne", s.split("važiti", 1)[1] if "važiti" in s else s):
                                cl.append((a["num"], s.strip()))
            cache[f["act"]] = cl
        for where, s in cache[f["act"]]:
            tail = s.split("važiti", 1)[1]
            if art in nums_in(tail):
                hits.append({"finding": f["id"], "law": f["law"], "citing_art": art, "clause_in": where, "clause": s[:300],
                             "euro": bool(re.search(r"eura", s))})
    (SW / "out" / "lapsed_check.json").write_text(json.dumps(hits, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(hits)} live findings cite from an article that a clause of the same law ends")
    for h in hits:
        print(f"  {h['finding']} {h['law'][:45]} čl. {h['citing_art']} <- čl. {h['clause_in']}: {h['clause'][:160]}")


if __name__ == "__main__":
    main()
