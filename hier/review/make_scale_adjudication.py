"""Adjudication inputs for the scaled (single-reviewer) review, one file per review batch.

Input:  hier/review/scale_out/S<i>.json   (one reviewer per bylaw, PILOT_BRIEF format)
Needs a decision: every finding rated sigurno or argument (any severity), and every
high-severity finding. Left out: pitanje of low/medium severity (kept as open questions),
and "none" entries.

Keys: S<batch>-<k> (k = index in the batch file).
Output: hier/review/scale_adjudicate/J_S<i>[a|b].json for every review batch that has no
adjudication input or output yet (batches over 16 rows are split in two). Rows {key, bylaw, kind, a, b: null}.
Usage: python -I -X utf8 hier/review/make_scale_adjudication.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ADJ = HERE / "scale_adjudicate"


def batch_files() -> list[Path]:
    return sorted((HERE / "scale_out").glob("S*.json"), key=lambda p: int(re.sub(r"\D", "", p.stem) or 0))


def rows_of(f: Path) -> list[dict]:
    try:
        items = json.loads(f.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        print("BAD JSON", f, e)
        return []
    return [{"key": f"{f.stem}-{k:02d}", "bylaw": x.get("bylaw"), "finding": x}
            for k, x in enumerate(items) if x.get("category") != "none"]


def scale_rows() -> list[dict]:
    return [r for f in batch_files() for r in rows_of(f)]


def needs(x: dict) -> bool:
    return x.get("confidence") in ("sigurno", "argument") or x.get("severity") == "high"


def main() -> None:
    import sys
    only = set(sys.argv[1:])        # batch ids whose reviewer has finished, e.g. S20 S23
    ADJ.mkdir(exist_ok=True)
    for f in batch_files():
        if only and f.stem not in only:
            continue
        if list(ADJ.glob(f"out_{f.stem}*.json")) or list(ADJ.glob(f"J_{f.stem}*.json")):
            continue
        items = [{"key": r["key"], "bylaw": r["bylaw"], "kind": "single", "a": r["finding"], "b": None}
                 for r in rows_of(f) if needs(r["finding"])]
        parts = [items]
        if len(items) > 16:                     # split by bylaw into two halves of similar size
            parts, cur = [[], []], 0
            for b in sorted({x["bylaw"] for x in items}, key=lambda b: -sum(x["bylaw"] == b for x in items)):
                cur = 0 if len(parts[0]) <= len(parts[1]) else 1
                parts[cur] += [x for x in items if x["bylaw"] == b]
        for suf, part in zip(("", ) if len(parts) == 1 else ("a", "b"), parts):
            (ADJ / f"J_{f.stem}{suf}.json").write_text(json.dumps(part, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"J_{f.stem}{suf}: {len(part)} rows, {len({x['bylaw'] for x in part})} bylaws")


if __name__ == "__main__":
    main()
