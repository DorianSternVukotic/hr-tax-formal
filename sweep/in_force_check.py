"""Second pass on which catalogued laws are still in force.

  python -I -X utf8 sweep/in_force_check.py

sweep/repeals.py was improved after the sweep had run (a law named after a
partial repeal of another law, as in 'prestaju važiti članci 48. – 80.
Pomorskog zakonika (…) i Zakon o morskim lukama (…)', and the 1991 'Zakon o
preuzimanju Zakona o X' laws, which are spent once Zakon o X is repealed).
Rather than rebuild the catalogue under a review already done, this script
compares sweep/out/repeals_v2.json (the improved scan) with sweep/laws.json
and writes sweep/out/in_force_corrections.json: the laws the catalogue holds
in force although a repeal clause takes them out.  make_findings.py marks
findings in those laws as not live.

A third pass reads the titles of the repealing laws in NN's index ('Zakon o
prestanku važenja Zakona o X').  Where the title misspells X ('luksuzne
proizvoda' for 'luksuzne proizvode'), the catalogue's exact title match
missed the repeal; here a title within edit distance 2 of exactly one law
still held in force counts as naming it.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    laws = {l["slug"]: l for l in json.loads((ROOT / "sweep" / "laws.json").read_text(encoding="utf-8"))["laws"]}
    rep = json.loads((ROOT / "sweep" / "out" / "repeals_v2.json").read_text(encoding="utf-8"))
    out: dict = {}
    for r in rep["clauses"]:
        if r["kind"] == "partial" or r["pending"]:
            continue
        l = laws.get(r["law"])
        if l is None or not l["in_force"]:
            continue
        out.setdefault(r["law"], {"title": l["title"], "base": l["base"], "by": r["by"], "kind": r["kind"],
                                   "clause": r["clause"][:400]})
    import sys
    sys.path.insert(0, str(ROOT / "sweep"))
    import catalog
    by_key: dict = {}
    for l in laws.values():
        by_key.setdefault(l["key"], []).append(l)
    for line in (ROOT / "data" / "nn_index.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        m = catalog.REPEAL.match(r["title"].strip().lower())
        k = catalog.law_key(m.group("target")) if m else None
        if not k or k in by_key:
            continue
        near = [l for kk, ls in by_key.items() if abs(len(kk) - len(k)) <= 2 and catalog.lev(k, kk, 2) <= 2 for l in ls]
        if len(near) == 1 and near[0]["in_force"] and near[0]["slug"] not in out:
            l = near[0]
            out[l["slug"]] = {"title": l["title"], "base": l["base"], "by": r["eli"], "kind": "repealed",
                              "clause": f"repealing law's title misspells the law: {r['title']}"}
    (ROOT / "sweep" / "out" / "in_force_corrections.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    n_in = sum(1 for l in laws.values() if l["in_force"])
    print(f"{len(out)} laws held in force by the catalogue are repealed by a clause found in the second pass; "
          f"in force: {n_in} -> {n_in - len(out)}")
    for s, x in sorted(out.items()):
        print(f"  {s}  (by {x['by']}, {x['kind']})")


if __name__ == "__main__":
    main()
