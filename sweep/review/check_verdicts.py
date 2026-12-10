"""Check reviewer verdict files against their batches.

  python -I -X utf8 sweep/review/check_verdicts.py [NNN ...]

For each batch: verdict file present, one verdict per packet in the same
order, valid verdict values, fault_type for faults, and whether the quoted
evidence is verbatim in the act (as make_findings checks it).
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sweep"))
REVIEW = ROOT / "sweep" / "review"
VALID = {"fault", "artefact", "unclear"}


def main() -> None:
    from make_findings import quote_ok
    want = set(sys.argv[1:])
    tot = Counter()
    for b in sorted(REVIEW.glob("batch_*.json")):
        n = b.stem.split("_")[1]
        if want and n not in want:
            continue
        packets = json.loads(b.read_text(encoding="utf-8"))
        vf = REVIEW / "verdicts" / b.name
        if not vf.exists():
            print(f"{n}: no verdicts yet")
            continue
        try:
            vs = json.loads(vf.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"{n}: unreadable {e!r}")
            continue
        probs = []
        if [p["cid"] for p in packets] != [v.get("cid") for v in vs]:
            probs.append(f"cid order/count mismatch ({len(vs)} verdicts for {len(packets)} packets)")
        c = Counter(v.get("verdict") for v in vs)
        tot.update(c)
        for v in vs:
            if v.get("verdict") not in VALID:
                probs.append(f"{v.get('cid')}: bad verdict {v.get('verdict')!r}")
            if v.get("verdict") == "fault":
                if not v.get("fault_type"):
                    probs.append(f"{v['cid']}: fault without fault_type")
                ev = v.get("evidence") or {}
                for side in ("citing", "target"):
                    eli, q = ev.get(f"{side}_eli"), ev.get(f"{side}_quote")
                    if eli and q and quote_ok(eli, q) is False:
                        probs.append(f"{v['cid']}: {side}_quote not verbatim in {eli}")
        print(f"{n}: {dict(c)}" + ("" if not probs else "  PROBLEMS: " + "; ".join(probs[:8])))
    print("total", dict(tot))


if __name__ == "__main__":
    main()
