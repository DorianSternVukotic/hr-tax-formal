"""Adjudication inputs for the law-grouped review (cheaper pipeline): every medium and high finding goes to an
adjudicator, whatever the reviewer's confidence, plus every claim that a bylaw is no longer in force. Low findings
and other "none" entries are kept as recorded but not adjudicated.

(Round 3 sent only high findings and medium ones rated sigurno/argument. The calibration showed that the Sonnet
reviewer rates many real medium findings "pitanje", so the filter was widened. `--extra` builds the rows the old
filter left out for batches already adjudicated: J_G<nn>p.json -> out_G<nn>p.json.)

Input:  hier/review/lawgroup_out/G<nn>.json      Keys: G<nn>-<k> (k = index in the batch file)
Output: hier/review/lawgroup_adjudicate/J_G<nn>.json, rows {key, bylaw, kind: "single"|"lapse_claim", a, b: null}
Usage:  python -I -X utf8 hier/review/make_group_adjudication.py G16 [G17 ...]   (batches whose reviewer finished)
        python -I -X utf8 hier/review/make_group_adjudication.py --extra G01 [G02 ...]
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ADJ = HERE / "lawgroup_adjudicate"


def needs(x: dict) -> bool:
    # From round 5 (G32+): "pitanje" findings are recorded but not adjudicated. In rounds 3-4 only 31 of 195 held
    # up (16%), at about 6.3M tokens per confirmed finding against 1.9M for "argument"/"sigurno" ones.
    return x.get("severity") in ("high", "medium") and x.get("confidence") != "pitanje"


def needs_old(x: dict) -> bool:
    sev, conf = x.get("severity"), x.get("confidence")
    return sev == "high" or (sev == "medium" and conf in ("sigurno", "argument"))


def is_lapse(x: dict) -> bool:
    return x.get("category") == "none" and bool(re.match(r"\s*(?:Lapsed|Repealed)", x.get("explanation") or ""))


def main(ids: list[str]) -> None:
    ADJ.mkdir(exist_ok=True)
    extra = "--extra" in ids
    for bid in [i for i in ids if i != "--extra"]:
        items = json.loads((HERE / "lawgroup_out" / f"{bid}.json").read_text(encoding="utf-8"))
        name = f"{bid}p" if extra else bid
        if (ADJ / f"J_{name}.json").exists() or (ADJ / f"out_{name}.json").exists():
            print(name, "already built")
            continue
        if extra:
            rows = [{"key": f"{bid}-{k:02d}", "bylaw": x.get("bylaw"), "kind": "single", "a": x, "b": None}
                    for k, x in enumerate(items) if x.get("category") != "none" and needs(x) and not needs_old(x)]
        else:
            rows = [{"key": f"{bid}-{k:02d}", "bylaw": x.get("bylaw"), "kind": "single", "a": x, "b": None}
                    for k, x in enumerate(items) if x.get("category") != "none" and needs(x)]
            # the reviewer's claims that a bylaw is no longer in force take it out of the review: verify them too
            rows += [{"key": f"{bid}-{k:02d}", "bylaw": x.get("bylaw"), "kind": "lapse_claim", "a": x, "b": None}
                     for k, x in enumerate(items) if is_lapse(x)]
        if not rows:
            print(name, "no rows")
            continue
        (ADJ / f"J_{name}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"J_{name}: {len(rows)} rows, {len({r['bylaw'] for r in rows})} bylaws "
              f"(of {sum(1 for x in items if x.get('category') != 'none')} findings)")


if __name__ == "__main__":
    main(sys.argv[1:])
