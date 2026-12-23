"""Hostile re-test of confirmed EU findings: an adjudicator acting as counsel for the state tries to knock each one down.

    pack [size] [KEY ...]   write eu_hostile/H<n>.json with every CONFIRMED finding of severity high not packed yet,
                            plus the named keys; findings of one batch stay together, about <size> a pack (default 8)
    sum                     results so far, one line each

Instructions for the tester: hier/review/PROMPTS.md, section "Stroga provjera". He writes eu_hostile/out_H<n>.json.
Usage:  python -I -X utf8 hier/review/eu_hostile.py pack|sum [...]
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ADJ, H = HERE / "eu_adjudicate", HERE / "eu_hostile"
FIELDS = ("key", "bylaw", "category", "bylaw_provision", "bylaw_quote", "eu_celex", "law_provision", "law_quote", "one_line", "severity")
# same defect as another finding in the list, tested once
TWIN = {"E26-00": "E25-00", "E01-01": "E83-00"}


def load(p: Path) -> list[dict]:
    return json.loads(p.read_text(encoding="utf-8"))


def decisions() -> dict[str, dict]:
    """key -> final decision; a second look (out_R) replaces the first adjudicator's UNSURE."""
    out = {}
    for pat in ("out_E*.json", "out_R*.json"):
        for p in sorted(ADJ.glob(pat)):
            out.update({r["key"]: r for r in load(p)})
    return out


def packs() -> list[Path]:
    return sorted((p for p in H.glob("H*.json")), key=lambda p: int(p.stem[1:]))


def main() -> None:
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "sum":
        c = Counter()
        dec = decisions()
        for p in packs():
            o = H / f"out_{p.name}"
            if not o.exists():
                print(p.stem, "no result yet")
                continue
            for r in load(o):
                c[r["result"]] += 1
                print(p.stem, r["key"], r["result"], "|", r.get("fix") or dec[r["key"]].get("one_line"))
        print(dict(c))
        return
    size = int(args.pop(0)) if args and args[0].isdigit() else 8
    done = {r["key"] for p in packs() for r in load(p)}
    n = max([int(p.stem[1:]) for p in packs()] or [0])
    dec = decisions()
    unknown = [k for k in args if dec.get(k, {}).get("verdict") != "CONFIRMED"]
    if unknown:
        sys.exit(f"not a confirmed finding: {unknown}")
    todo = [r for k, r in dec.items() if r["verdict"] == "CONFIRMED" and k not in done and k not in TWIN
            and (r.get("severity") == "high" or k in args)]
    todo.sort(key=lambda r: [int(x) for x in re.findall(r"\d+", r["key"])])
    out: list[list[dict]] = []
    for r in todo:
        same = out and out[-1][-1]["key"].split("-")[0] == r["key"].split("-")[0]
        if out and (len(out[-1]) < size or (same and len(out[-1]) < size + 2)):
            out[-1].append(r)
        else:
            out.append([r])
    for k, pack in enumerate(out, n + 1):
        rows = [{f: r.get(f) for f in FIELDS} for r in pack]
        (H / f"H{k}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"H{k}", len(rows), [r["key"] for r in rows])


if __name__ == "__main__":
    main()
