"""Group per-version reference hits into distinct findings with date ranges."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "audit" / "out"


def main(conf=("high", "medium")) -> list[dict]:
    rows = json.loads((OUT / "refs.json").read_text(encoding="utf-8"))
    dates: dict[str, list[str]] = {}
    for r in rows:
        dates.setdefault(r["act"], [])
        if r["date"] not in dates[r["act"]]:
            dates[r["act"]].append(r["date"])
    for k in dates:
        dates[k].sort()
    groups: dict = {}
    for r in rows:
        if r["status"] in ("ok", "external", "unchecked") or r["confidence"] not in conf:
            continue
        key = (r["act"], r["art"], r["st"], r["to"], r["text"], r["why"])
        g = groups.setdefault(key, {"act": r["act"], "art": r["art"], "st": r["st"], "to": r["to"],
                                    "text": r["text"], "why": r["why"], "status": r["status"],
                                    "confidence": r["confidence"], "target_act": r["target_act"],
                                    "scope": r["scope"], "dates": []})
        g["dates"].append(r["date"])
    out = []
    for g in groups.values():
        ds = sorted(set(g["dates"]))
        g["from"], g["to_date"] = ds[0], ds[-1]
        g["live"] = ds[-1] == dates[g["act"]][-1]
        del g["dates"]
        out.append(g)
    out.sort(key=lambda g: (g["act"], not g["live"], g["art"]))
    (OUT / "ref_findings.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


if __name__ == "__main__":
    res = main()
    act = sys.argv[1] if len(sys.argv) > 1 else None
    for g in res:
        if act and g["act"] != act:
            continue
        print(f"{g['act']:12} čl.{g['art']:5} st{g['st'] or '-':3} {'LIVE' if g['live'] else '    '} {g['from']}..{g['to_date']} "
              f"[{g['status']}/{g['confidence']}] «{g['text'][:70]}» -> {g['why'][:90]}")
    print(len(res), "distinct;", sum(g["live"] for g in res), "live")
