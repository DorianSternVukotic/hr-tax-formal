"""Blind re-check of the scaled adjudication: a random sample of CONFIRMED findings goes to a fresh
adjudicator who sees only the reviewer's finding (not the first verdict). Agreement = share still CONFIRMED.

Output: hier/review/scale_adjudicate/recheck/J_RC<i>.json (rows {key, bylaw, kind, a, b: null}),
        hier/review/scale_adjudicate/recheck/sample.json (keys and first verdicts, for the comparison).
Usage:  python -I -X utf8 hier/review/make_recheck.py [N=30] [parts=2]
        python -I -X utf8 hier/review/make_recheck.py --compare
"""
from __future__ import annotations

import json
import random
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ADJ = HERE / "scale_adjudicate"
RC = ADJ / "recheck"
sys.path.insert(0, str(HERE))
import make_scale_adjudication as msa  # noqa: E402


def first_verdicts() -> dict:
    out = {}
    for f in sorted(ADJ.glob("out_*.json")):
        for x in json.loads(f.read_text(encoding="utf-8")):
            out[x["key"]] = x
    return out


def build(n: int, parts: int) -> None:
    RC.mkdir(exist_ok=True)
    rows = {r["key"]: r for r in msa.scale_rows()}
    fv = first_verdicts()
    conf = sorted(k for k, v in fv.items() if v["verdict"] == "CONFIRMED" and k in rows)
    # stratify: all severities in proportion, fixed seed
    rnd = random.Random(20261204)
    by_sev: dict = {}
    for k in conf:
        by_sev.setdefault(fv[k].get("severity"), []).append(k)
    pick = []
    for sev, ks in sorted(by_sev.items(), key=lambda kv: str(kv[0])):
        m = max(1, round(n * len(ks) / len(conf)))
        pick += rnd.sample(ks, min(m, len(ks)))
    pick = sorted(pick)[:max(n, len(pick))]
    items = [{"key": k, "bylaw": rows[k]["bylaw"], "kind": "single", "a": rows[k]["finding"], "b": None} for k in pick]
    rnd.shuffle(items)
    for i in range(parts):
        part = items[i::parts]
        (RC / f"J_RC{i}.json").write_text(json.dumps(part, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"J_RC{i}: {len(part)} rows")
    (RC / "sample.json").write_text(json.dumps({k: {"verdict": fv[k]["verdict"], "severity": fv[k].get("severity")}
                                                for k in pick}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(pick), "of", len(conf), "confirmed;", Counter(fv[k].get("severity") for k in pick))


def compare() -> dict:
    s = json.loads((RC / "sample.json").read_text(encoding="utf-8"))
    second = {}
    for f in RC.glob("out_RC*.json"):
        for x in json.loads(f.read_text(encoding="utf-8")):
            second[x["key"]] = x
    done = [k for k in s if k in second]
    agree = [k for k in done if second[k]["verdict"] == "CONFIRMED"]
    sev_same = [k for k in agree if second[k].get("severity") == s[k]["severity"]]
    res = {"sampled": len(s), "rechecked": len(done), "still_confirmed": len(agree),
           "second_verdicts": dict(Counter(second[k]["verdict"] for k in done)),
           "same_severity": len(sev_same),
           "disagreements": [{"key": k, "first": s[k], "second": {"verdict": second[k]["verdict"],
                                                                   "severity": second[k].get("severity"),
                                                                   "reason": second[k].get("reason", "")[:400]}}
                             for k in done if k not in agree]}
    (RC / "compare.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "disagreements"}, indent=1))
    return res


if __name__ == "__main__":
    if "--compare" in sys.argv:
        compare()
    else:
        a = [x for x in sys.argv[1:] if not x.startswith("-")]
        build(int(a[0]) if a else 30, int(a[1]) if len(a) > 1 else 2)
