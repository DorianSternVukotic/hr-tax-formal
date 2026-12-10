"""Tables for sweep/REPORT.md from the review and the findings.

  python -I -X utf8 sweep/report_tables.py > sweep/out/report_tables.md

Reads sweep/review/selection.json (candidates per category and how many were
reviewed), sweep/out/verdicts_final.json (verdicts after adjudication and the
digitisation rule) and sweep/findings.json.
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "sweep" / "out"
REVIEW = ROOT / "sweep" / "review"

KIND_NAMES = {"REF": "cross-reference", "F3": "unappliable amendment", "CIT": "gazette citation",
              "F4": "labels", "F5": "quotes/parentheses", "META": "ELI metadata", "STALE": "stale reference",
              "TITLE": "register title"}


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95 % Wilson score interval for a proportion k/n."""
    if n == 0:
        return 0.0, 1.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


CAUSE_MAP = {"source ocr": "digitisation", "historical citation of earlier law": "scope",
             "same act renumbered first": "consolidation", "parser/consolidation": "parser"}


def cause_of(v: dict) -> str:
    k = (v.get("artefact_cause") or "").split(":")[0].strip().lower()
    if not k:
        e = v.get("explanation", "")
        k = "digitisation" if re.search(r"digitis|transcription|web text", e) else "catalogue" if "index" in e else "other"
    return CAUSE_MAP.get(k, k)


def main() -> None:
    sel = json.loads((REVIEW / "selection.json").read_text(encoding="utf-8"))
    verdicts = json.loads((OUT / "verdicts_final.json").read_text(encoding="utf-8"))
    cat_of = {}
    for f in REVIEW.glob("batch_*.json"):
        for p in json.loads(f.read_text(encoding="utf-8")):
            cat_of[p["cid"]] = p["review_category"]
    per = defaultdict(Counter)
    for v in verdicts:
        per[cat_of.get(v["cid"], "?")][v["verdict"]] += 1

    print("## Review outcome per detector category\n")
    print("| Tier | Category | Candidates | Reviewed | Fault | Artefact | Unclear | Precision | Est. faults |")
    print("|---|---|---:|---:|---:|---:|---:|---:|---:|")
    tot = Counter()
    lo_sum = hi_sum = est_sum = 0.0
    for cat, s in sorted(sel.items(), key=lambda kv: (kv[0].split()[0], kv[0])):
        c = per.get(cat, Counter())
        n = sum(c.values())
        tier, rest = cat.split(" ", 1)
        prec = c["fault"] / n if n else None
        if s["full"]:
            est, rng = c["fault"], ""
            lo = hi = c["fault"]
        else:
            # faults found in the sample plus the estimate for the unreviewed rest
            a, b = wilson(c["fault"], n)
            rest_n = s["total"] - n
            est = c["fault"] + prec * rest_n
            lo, hi = c["fault"] + a * rest_n, c["fault"] + b * rest_n
            rng = f" ({lo:.0f}–{hi:.0f})"
        est_sum += est; lo_sum += lo; hi_sum += hi
        tot.update({"cands": s["total"], "rev": n, **c})
        print(f"| {tier} | {rest} | {s['total']} | {n}{'' if s['full'] else ' (sample)'} | {c['fault']} | "
              f"{c['artefact']} | {c['unclear']} | {'' if prec is None else f'{prec:.0%}'} | "
              f"{('' if s['full'] else '≈') + f'{est:.0f}'}{rng} |")
    print(f"| | **all** | {tot['cands']} | {tot['rev']} | {tot['fault']} | {tot['artefact']} | {tot['unclear']} | | "
          f"**≈{est_sum:.0f}** ({lo_sum:.0f}–{hi_sum:.0f}) |\n")
    print("Est. faults: for fully reviewed categories, the faults found; for sampled categories, the faults "
          "found in the sample plus the sample precision times the unreviewed candidates, with a 95 % Wilson "
          "interval in brackets. The total interval adds the per-category bounds, so it is conservative.\n")

    # artefact causes
    causes = Counter()
    for v in verdicts:
        if v["verdict"] in ("artefact", "unclear"):
            causes[cause_of(v)] += 1
    print("## Causes of rejected candidates\n")
    print("| Cause (first word of the reviewer's label) | Candidates |\n|---|---:|")
    for k, n in causes.most_common(12):
        print(f"| {k} | {n} |")
    print()

    f = json.loads((ROOT / "sweep" / "findings.json").read_text(encoding="utf-8"))
    print("## Verified findings\n")
    by = Counter((x["kind"], x.get("fault_type") or x.get("cert", {}).get("type") or "") for x in f)
    print("| Kind | Fault type | Findings | Live today | With Lean certificate |\n|---|---|---:|---:|---:|")
    for (k, t), n in sorted(by.items(), key=lambda kv: (-kv[1])):
        xs = [x for x in f if x["kind"] == k and (x.get("fault_type") or x.get("cert", {}).get("type") or "") == t]
        print(f"| {KIND_NAMES.get(k, k)} | {t} | {n} | {sum(1 for x in xs if x.get('live'))} | "
              f"{sum(1 for x in xs if x.get('cert'))} |")
    print(f"| **all** | | {len(f)} | {sum(1 for x in f if x.get('live'))} | {sum(1 for x in f if x.get('cert'))} |\n")
    laws = Counter(x.get("law") or x["act"] for x in f)
    print("## Laws with most findings\n\n| Law | Findings |\n|---|---:|")
    for l, n in laws.most_common(15):
        print(f"| {l} | {n} |")
    print(f"\nFindings fall in {len(laws)} distinct laws.")
    prov = Counter(x.get("provision") for x in f if x["kind"] == "REF")
    print(f"\nREF findings by provision type: {dict(prov)}")
    sev = Counter(x.get("severity") for x in f)
    print(f"\nSeverity: {dict(sev)}")


if __name__ == "__main__":
    main()
