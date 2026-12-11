"""Evaluate the cheaper law-grouped pipeline.

1. Calibration: on bylaws reviewed earlier (pilot/scale, confirmed findings = reference), which reference findings
   did the new pipeline find again? A new finding matches a reference one when it is on the same bylaw and their
   bylaw provisions share an article number (or annex). Matches are candidates: unmatched and doubtful ones are
   printed for a manual check, and manual decisions can be recorded in lawgroup_eval_manual.json
   ({"<ref key>": "<new key>" | null}).
2. New bylaws: confirmed findings by severity.
3. Cost: tokens per bylaw of the new reviewers and adjudicators (hier/out/token_usage.json; run token_usage.py
   first) against the earlier scale pipeline.

Output: hier/review/lawgroup_eval.json and a printed summary.
Usage:  python -I -X utf8 hier/review/eval_lawgroup.py [G01-G15]   (batch range; default all batches)
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REP = HERE.parent / "out" / "report"


def load(p: Path, default=None):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def arts(prov: str | None) -> set[str]:
    s = (prov or "").lower()
    out = set(re.findall(r"(?:čl(?:anak|anka|\.)?|članci|čl\.)\s*(\d+\.?[a-z]?)", s))
    out |= {n for grp in re.findall(r"čl(?:\.|anci|anka)?\s*((?:\d+[a-z]?\.?\s*(?:,|i|-|–|do)\s*)+\d+[a-z]?)", s)
            for n in re.findall(r"\d+[a-z]?", grp)}
    out |= {"P" + p for p in re.findall(r"prilog\w*\s*([ivx\d]+)", s)}
    out |= {"P" + p for p in re.findall(r"dodat\w*\s*([ivx\d]+)", s)}
    return {a.rstrip(".") for a in out}


def batch_set(arg: str | None) -> set[str] | None:
    if not arg:
        return None
    a, b = arg.split("-")
    return {f"G{i:02d}" for i in range(int(a[1:]), int(b[1:]) + 1)}


def main() -> None:
    bs = batch_set(sys.argv[1] if len(sys.argv) > 1 else None)
    rows = [r for r in load(HERE / "lawgroup_bylaws.json", []) if bs is None or r.get("batch") in bs]
    cal = {r["eli"] for r in rows if r.get("calibration")}
    new = {r["eli"] for r in rows if not r.get("calibration")}
    ref = [x for f in ("final_bylaw_findings.json", "final_scale_findings.json")
           for x in load(REP / f, []) if x.get("bylaw") in cal and x.get("verdict") == "CONFIRMED"]
    raw, conf, gone = [], [], {}
    for f in sorted((HERE / "lawgroup_out").glob("G*.json")):
        if bs is not None and f.stem not in bs:
            continue
        for k, x in enumerate(load(f, [])):
            x = dict(x, key=f"{f.stem}-{k:02d}")
            if x.get("category") == "none":
                if re.match(r"\s*(?:Lapsed|Repealed)", x.get("explanation") or ""):
                    gone[x.get("bylaw")] = (x.get("explanation") or "")[:160]
                continue
            raw.append(x)
    adj = {}
    for f in sorted((HERE / "lawgroup_adjudicate").glob("out_G*.json")):
        for x in load(f, []):
            adj[x["key"]] = x
    for x in raw:
        a = adj.get(x["key"])
        if a and a.get("verdict") == "CONFIRMED":
            conf.append(dict(a, key=x["key"]))
        elif not a and x.get("severity") == "low":
            pass
    manual = load(HERE / "lawgroup_eval_manual.json", {})
    # lapse claims the adjudicator confirmed: those bylaws were not reviewed, so their reference findings drop out
    lapsed = {a["bylaw"]: a.get("status") for a in adj.values() if a.get("status") and a.get("verdict") == "CONFIRMED"
              and a.get("status") not in ("in_force", "orphan")}
    res_lapsed_ref = [r for r in ref if r["bylaw"] in lapsed]
    ref = [r for r in ref if r["bylaw"] not in lapsed]

    def match(r, pool):
        if r["key"] in manual:
            m = manual[r["key"]]
            return next((p for p in pool if p["key"] == m), None) if m else None
        ra = arts(r.get("bylaw_provision"))
        for p in pool:
            if p.get("bylaw") == r["bylaw"] and ra & arts(p.get("bylaw_provision")):
                return p
        return None

    res = {"calibration_bylaws": len(cal), "new_bylaws": len(new), "not_in_force_per_new_reviewer": gone,
           "not_in_force_confirmed": lapsed,
           "reference_on_lapsed_bylaws": [{"key": r["key"], "bylaw": r["bylaw"], "sev": r.get("severity"),
                                           "one_line": r.get("one_line")} for r in res_lapsed_ref]}
    by_sev = defaultdict(lambda: Counter())
    unmatched = []
    for r in ref:
        sev = r.get("severity")
        m_conf = match(r, conf)
        m_raw = match(r, raw)
        by_sev[sev]["reference"] += 1
        by_sev[sev]["found_by_reviewer"] += bool(m_raw)
        by_sev[sev]["confirmed_again"] += bool(m_conf)
        if not m_conf:
            unmatched.append({"ref": r["key"], "bylaw": r["bylaw"], "sev": sev, "prov": r.get("bylaw_provision"),
                              "one_line": r.get("one_line"), "raw_match": m_raw and m_raw["key"],
                              "raw_match_verdict": m_raw and (adj.get(m_raw["key"]) or {}).get("verdict"),
                              "raw_match_sev": m_raw and m_raw.get("severity")})
    res["recall"] = {k: dict(v) for k, v in by_sev.items()}
    extra = [x for x in conf if x["bylaw"] in cal and not any(
        x["bylaw"] == r["bylaw"] and arts(x.get("bylaw_provision")) & arts(r.get("bylaw_provision")) for r in ref)]
    res["extra_on_calibration"] = [{"key": x["key"], "bylaw": x["bylaw"], "sev": x.get("severity"),
                                    "prov": x.get("bylaw_provision"), "one_line": x.get("one_line")} for x in extra]
    res["unmatched_reference"] = unmatched
    res["new_bylaws_confirmed"] = dict(Counter(x.get("severity") for x in conf if x["bylaw"] in new))
    res["new_bylaws_with_finding"] = len({x["bylaw"] for x in conf if x["bylaw"] in new})
    res["raw_counts"] = dict(Counter(f"{x.get('severity')}/{x.get('confidence')}" for x in raw).most_common())
    res["adjudicated"] = dict(Counter(a.get("verdict") for a in adj.values()))
    tok = load(HERE.parent / "out" / "token_usage.json", {})
    cost = defaultdict(lambda: Counter())
    for a in tok.get("agents", []):
        d = a.get("description") or ""
        m = re.search(r"Law-group review (G\d+)|Adjudicate law-group (G\d+)", d)
        if bs is not None and d.startswith(("Law-group review", "Adjudicate law-group")) and not (m and (m.group(1) or m.group(2)) in bs):
            continue
        g = ("new_review" if d.startswith("Law-group review") else "new_adjudication" if d.startswith("Adjudicate law-group")
             else "old_review" if d.startswith("Scale review") else "old_adjudication" if d.startswith("Adjudicate scale batch")
             else None)
        if g:
            cost[g]["agents"] += 1
            cost[g]["total"] += a["total"]
            cost[g]["output"] += a["output_tokens"]
            for m, n in a.get("models", {}).items():
                cost[g]["req:" + str(m)] += n
    n_new = len(rows)
    n_old = len(load(HERE / "scale_bylaws.json", []))
    res["cost"] = {k: dict(v) for k, v in cost.items()}
    if cost:
        res["per_bylaw"] = {
            "new_review": round(cost["new_review"]["total"] / max(n_new, 1)),
            "new_adjudication": round(cost["new_adjudication"]["total"] / max(n_new, 1)),
            "old_review": round(cost["old_review"]["total"] / max(n_old, 1)),
            "old_adjudication": round(cost["old_adjudication"]["total"] / max(n_old, 1))}
    num = lambda b: int(b[1:])  # G100 sorts after G99
    res["batches"] = sorted(bs, key=num) if bs else "all"
    out = HERE / ("lawgroup_eval.json" if bs is None or "G01" in bs
                  else f"lawgroup_eval_{min(bs, key=num)}_{max(bs, key=num)}.json")
    out.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k not in ("unmatched_reference", "extra_on_calibration")},
                     ensure_ascii=False, indent=1))
    print("\nUNMATCHED reference findings:")
    for u in unmatched:
        print(f" {u['ref']:8} {u['bylaw']:14} {u['sev']:6} {str(u['prov'])[:40]:40} raw={u['raw_match']}({u['raw_match_sev']},{u['raw_match_verdict']}) | {str(u['one_line'])[:150]}")
    print("\nEXTRA confirmed on calibration bylaws (not in reference):")
    for x in res["extra_on_calibration"]:
        print(f" {x['key']:8} {x['bylaw']:14} {x['sev']:6} {str(x['prov'])[:40]:40} | {str(x['one_line'])[:150]}")


if __name__ == "__main__":
    main()
