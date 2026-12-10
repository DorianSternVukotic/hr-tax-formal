"""Batches for adjudication from hier/review/reconciled.json.

Needs a decision:
  single       found by one reviewer only, rated argument or sigurno, or high severity;
  agreed-high  found by both, one of them rated high.
Left out: single 'pitanje' findings of low/medium severity (kept as open questions).

Output: hier/review/adjudicate/J<i>.json   Usage: python -I -X utf8 hier/review/make_adjudication.py [bylaws_per_batch]
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent


def strip(x: dict | None) -> dict | None:
    return {k: v for k, v in x.items() if not k.startswith("_")} if x else None


def main(per: int) -> None:
    rows = json.loads((HERE / "reconciled.json").read_text(encoding="utf-8"))
    need = defaultdict(list)
    for i, r in enumerate(rows):
        sev_high = r["severity"] == "high"
        if r["agree"] and sev_high:
            kind = "agreed-high"
        elif not r["agree"] and (r["max_conf"] >= 2 or sev_high):
            kind = "single"
        else:
            continue
        need[r["bylaw"]].append({"key": f"R{i:03d}", "bylaw": r["bylaw"], "kind": kind, "a": strip(r["a"]), "b": strip(r["b"])})
    d = HERE / "adjudicate"
    d.mkdir(exist_ok=True)
    for old in d.glob("J*.json"):
        old.unlink()
    bylaws = sorted(need, key=lambda b: -len(need[b]))
    batches: list[list[str]] = [[] for _ in range(max(1, -(-len(bylaws) // per)))]
    for k, b in enumerate(bylaws):   # snake order balances the load
        n = len(batches)
        batches[k % n if (k // n) % 2 == 0 else n - 1 - k % n].append(b)
    for i, bs in enumerate(batches):
        items = [x for b in bs for x in need[b]]
        (d / f"J{i}.json").write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"J{i}: {len(items)} rows, bylaws {', '.join(bs)}")
    print(sum(len(v) for v in need.values()), "rows to adjudicate;",
          sum(1 for v in need.values() for x in v if x["kind"] == "agreed-high"), "agreed-high")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 5)
