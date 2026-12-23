"""Second look at findings the EU adjudicators left UNSURE because a judgment or act was not cached.

    list                show every UNSURE row, the documents it needs and which of them are cached now
    pack [size]         write J_R<nn>.json with rows not packed yet that have at least one needed document cached;
                        rows of one batch stay together, about <size> rows a pack (default 6)

The adjudicator writes out_R<nn>.json (same keys, same fields); a decision there replaces the one in out_E<nn>.json.
Quotes: hier/review/eu_adjudication.py check R01
Usage:  python -I -X utf8 hier/review/eu_second.py list|pack [size]
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ADJ, TEXT = HERE / "eu_adjudicate", ROOT / "data" / "eurlex" / "text"
CELEX = re.compile(r"\b(?:[356]\d{4}[A-Z]{1,2}\d{4}|1\d{4}[A-Z](?:/TXT|\d{3}))\b")

# rows whose first adjudicator named the missing text only in words
EXTRA = {"E01-11": ["32023L2673"], "E03-05": ["62006CJ0350", "62010CJ0214", "62010CJ0337"], "E07-01": ["32024R1157", "62012CJ0292"]}


def load(p: Path) -> list[dict]:
    return json.loads(p.read_text(encoding="utf-8"))


def cached(c: str) -> bool:
    return any((TEXT / f"{c}.{l}.html.gz").exists() for l in ("hrv", "eng"))


def unsure() -> list[dict]:
    rows = []
    for p in sorted(ADJ.glob("out_E*.json")):
        b = p.stem[4:]
        claims = {r["key"]: r["a"] for r in load(ADJ / f"J_{b}.json")}
        for r in load(p):
            if r["verdict"] == "UNSURE":
                need = list(dict.fromkeys(CELEX.findall(json.dumps(r.get("needs") or [], ensure_ascii=False)) + EXTRA.get(r["key"], [])))
                rows.append({"key": r["key"], "batch": b, "a": claims[r["key"]], "first": r,
                             "cached": [c for c in need if cached(c)], "missing": [c for c in need if not cached(c)]})
    return rows


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    rows = unsure()
    if cmd == "list":
        for r in rows:
            print(r["key"], "cached", r["cached"], "missing", r["missing"], "|", str(r["first"].get("needs"))[:160])
        print(len(rows), "unsure;", sum(bool(r["cached"]) for r in rows), "with a needed text cached")
        return
    size = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    done = {x["key"] for p in ADJ.glob("J_R*.json") for x in load(p)}
    n = max([int(p.stem[3:]) for p in ADJ.glob("J_R*.json")] or [0])
    todo = [r for r in rows if r["cached"] and r["key"] not in done]
    packs: list[list[dict]] = []
    for r in todo:
        if packs and (len(packs[-1]) < size or packs[-1][-1]["batch"] == r["batch"]):
            packs[-1].append(r)
        else:
            packs.append([r])
    for k, pack in enumerate(packs, n + 1):
        (ADJ / f"J_R{k:02d}.json").write_text(json.dumps(pack, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"R{k:02d}", len(pack), "rows", [r["key"] for r in pack])


if __name__ == "__main__":
    main()
