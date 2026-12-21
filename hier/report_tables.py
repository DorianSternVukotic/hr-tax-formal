"""Appendices of the hierarchy report, built from the reviewed JSON files.

  A  bylaws vs laws, Ustav, EU law (semantic review, two reviewers + adjudication)
  B  laws: EU citations, text defects, stale references, abolished bodies (verified samples)
  C  Constitutional Court decisions vs the legislator (verified)
  D  our own data: catalogue corrections and corpus limits
  stats.json: the numbers quoted in the report

Output: hier/out/report/*.md   Usage: python -I -X utf8 hier/report_tables.py
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REV = ROOT / "hier" / "review"
OUT = ROOT / "hier" / "out" / "report"
SEV = {"high": 0, "medium": 1, "low": 2, None: 3}
CONF = {"sigurno": 0, "argument": 1, "pitanje": 2}


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def md_escape(s: str | None) -> str:
    return (s or "").replace("|", "\\|").replace("\n", " ").strip()


def titles() -> dict[str, str]:
    out = {}
    for line in (ROOT / "data" / "nn_index.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        out[r["eli"]] = r["title"].replace("\u00ad", "")
    return out


def not_in_force_now() -> dict[str, str]:
    """Bylaws an adjudicator of the law-grouped review found repealed or lapsed (lapse_claim rows CONFIRMED).
    Findings of earlier rounds on these bylaws are dropped: the review is of bylaws in force today."""
    out = {}
    for f in sorted((REV / "lawgroup_adjudicate").glob("out_G*.json")) if (REV / "lawgroup_adjudicate").exists() else []:
        for x in load(f):
            # "orphan" (basis repealed, bylaw never repealed) is still formally in force: its findings stay
            if x.get("status") and x.get("verdict") == "CONFIRMED" and x.get("status") not in ("in_force", "orphan"):
                out[x["bylaw"]] = f"{x['status']}: {(x.get('reason') or '')[:200]}"
    return out


def drop_not_in_force(final: list[dict], c: Counter) -> list[dict]:
    gone = not_in_force_now()
    keep = [f for f in final if f["bylaw"] not in gone]
    c[("dropped_not_in_force", "")] = len(final) - len(keep)
    return drop_court_annulled(keep, c)


def drop_court_annulled(final: list[dict], c: Counter) -> list[dict]:
    """Findings whose provision the Constitutional Court had already annulled (hier/review/court_annulled.json,
    read against the USRH decisions in the NN cache). The adjudicators' records stay as they were."""
    gone = {x["key"] for x in load(REV / "court_annulled.json")}
    keep = [f for f in final if f.get("key") not in gone]
    c[("dropped_court_annulled", "")] = len(final) - len(keep)
    return keep


def bylaw_findings(stats: dict, T: dict) -> list[dict]:
    """Final list: agreed findings (not high) as reported by both, plus adjudicated CONFIRMED."""
    rows = load(REV / "reconciled.json")
    adj = {}
    for f in sorted((REV / "adjudicate").glob("out_J*.json")):
        for x in load(f):
            adj[x["key"]] = x
    final, c = [], Counter()
    for i, r in enumerate(rows):
        key = f"R{i:03d}"
        src = r["a"] or r["b"]
        if key in adj:
            d = adj[key]
            c[("adjudicated", d["verdict"])] += 1
            if d["verdict"] != "CONFIRMED":
                continue
            final.append({**d, "basis": "two reviewers + adjudicator" if r["agree"] else "one reviewer + adjudicator",
                          "title": src.get("title") or T.get(r["bylaw"], "")})
        elif r["agree"]:
            a, b = r["a"], r["b"]
            conf = min((a.get("confidence"), b.get("confidence")), key=lambda x: CONF.get(x, 3))
            c[("agreed", conf)] += 1
            best = a if CONF.get(a.get("confidence"), 3) <= CONF.get(b.get("confidence"), 3) else b
            final.append({"key": key, "bylaw": r["bylaw"], "verdict": "AGREED", "confidence": conf,
                          "severity": r["severity"], "category": best.get("category"),
                          "bylaw_provision": best.get("bylaw_provision"), "bylaw_quote": best.get("bylaw_quote"),
                          "law_provision": best.get("law_provision"), "law_quote": best.get("law_quote"),
                          "reason": best.get("explanation"), "one_line": "", "basis": "two reviewers",
                          "title": best.get("title") or T.get(r["bylaw"], "")})
        else:
            c[("single_not_adjudicated", src.get("confidence"))] += 1
    final = drop_not_in_force(dedupe(final, c), c)
    stats["bylaw_review"] = {f"{k[0]}:{k[1]}": v for k, v in sorted(c.items())}
    stats["bylaw_review"]["final"] = len(final)
    stats["bylaw_review"]["final_by_severity"] = dict(Counter(f.get("severity") for f in final))
    stats["bylaw_review"]["final_by_category"] = dict(Counter(re.split(r"[ (]", f.get("category") or "?")[0] for f in final))
    stats["bylaw_review"]["bylaws"] = len({r["bylaw"] for r in rows})
    stats["bylaw_review"]["bylaws_with_finding"] = len({f["bylaw"] for f in final})
    return final


def scale_findings(stats: dict, T: dict) -> list[dict]:
    """Scaled review: one reviewer per bylaw; a finding is final only if an adjudicator confirmed it."""
    sdir = REV / "scale_out"
    if not sdir.exists():
        return []
    import importlib.util
    spec = importlib.util.spec_from_file_location("msa", REV / "make_scale_adjudication.py")
    msa = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(msa)
    rows = msa.scale_rows()
    reviewed = set()
    for f in sdir.glob("S*.json"):
        try:
            reviewed |= {x.get("bylaw") for x in load(f)}
        except json.JSONDecodeError:
            pass
    adj = {}
    for f in sorted((REV / "scale_adjudicate").glob("out_*.json")) if (REV / "scale_adjudicate").exists() else []:
        for x in load(f):
            adj[x["key"]] = x
    final, c = [], Counter()
    for r in rows:
        x = r["finding"]
        if r["key"] in adj:
            d = adj[r["key"]]
            c[("adjudicated", d["verdict"])] += 1
            if d["verdict"] == "CONFIRMED":
                final.append({**d, "basis": "one reviewer + adjudicator", "title": x.get("title") or T.get(r["bylaw"], "")})
        elif msa.needs(x):
            c[("pending_adjudication", x.get("confidence"))] += 1
        else:
            c[("not_adjudicated", x.get("confidence"))] += 1
    final = drop_not_in_force(dedupe(final, c), c)
    stats["scale_review"] = {f"{k[0]}:{k[1]}": v for k, v in sorted(c.items())}
    stats["scale_review"]["bylaws"] = len(reviewed)
    stats["scale_review"]["raw_findings"] = len(rows)
    stats["scale_review"]["final"] = len(final)
    stats["scale_review"]["bylaws_with_finding"] = len({f["bylaw"] for f in final})
    stats["scale_review"]["bylaws_with_high"] = len({f["bylaw"] for f in final if f.get("severity") == "high"})
    stats["scale_review"]["final_by_severity"] = dict(Counter(f.get("severity") for f in final))
    stats["scale_review"]["final_by_category"] = dict(Counter(re.split(r"[ (]", f.get("category") or "?")[0] for f in final))
    stats["scale_review"]["strata"] = strata_stats(rows, adj, reviewed, final, msa.needs)
    return final


def lawgroup_findings(stats: dict, T: dict, earlier: list[dict]) -> list[dict]:
    """Law-grouped review (cheaper pipeline): one Sonnet reviewer per law group, an Opus adjudicator for every
    medium/high finding and every claim that a bylaw is not in force. Findings on bylaws reviewed earlier are kept
    only when no earlier final finding covers the same provision (dedupe key as above)."""
    picks = load(REV / "lawgroup_bylaws.json")
    # only batches whose review has landed: planned batches of the next round are not counted as reviewed
    picks = [p for p in picks or [] if (REV / "lawgroup_out" / f"{p['batch']}.json").exists()]
    if not picks:
        return []
    import importlib.util
    spec = importlib.util.spec_from_file_location("mga", REV / "make_group_adjudication.py")
    mga = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mga)
    adj = {}
    for f in sorted((REV / "lawgroup_adjudicate").glob("out_G*.json")) if (REV / "lawgroup_adjudicate").exists() else []:
        for x in load(f):
            adj[x["key"]] = x
    batches = {p["batch"] for p in picks}
    reviewed, raw = set(), []
    for b in sorted(batches):
        items = load(REV / "lawgroup_out" / f"{b}.json")
        reviewed |= {x.get("bylaw") for x in items}
        raw += [dict(x, key=f"{b}-{k:02d}") for k, x in enumerate(items)]
    gone = not_in_force_now()
    c, final = Counter(), []
    for x in raw:
        if x.get("category") == "none":
            continue
        d = adj.get(x["key"])
        if d:
            c[("adjudicated", d["verdict"])] += 1
            if d["verdict"] == "CONFIRMED":
                final.append({**d, "key": x["key"], "basis": "one reviewer (lighter model) + adjudicator",
                              "title": x.get("title") or T.get(x.get("bylaw"), "")})
        elif mga.needs(x):
            c[("pending_adjudication", x.get("confidence"))] += 1
        else:
            c[("not_adjudicated", x.get("confidence"))] += 1
    final = drop_court_annulled(dedupe(final, c), c)

    def akey(f):
        return {re.sub(r"\s+", "", m).lower() for m in re.findall(r"čl\.\s*(\d+\.?\s?[a-z]?)", f.get("bylaw_provision") or "")}
    seen = [f for f in earlier]
    new = [f for f in final if not any(g["bylaw"] == f["bylaw"] and akey(g) & akey(f) for g in seen)]
    c[("same_as_earlier_round", "")] = len(final) - len(new)
    cal = {p["eli"] for p in picks if p.get("calibration")}
    fresh = {p["eli"] for p in picks if not p.get("calibration")}
    in_force = fresh & reviewed - set(gone)
    st = {f"{k[0]}:{k[1]}": v for k, v in sorted(c.items())}
    st.update({"batches": len(batches), "bylaws": len(picks), "calibration": len(cal), "new": len(fresh),
               "new_not_in_force": len(fresh & set(gone)), "new_in_force_reviewed": len(in_force),
               "final": len(new), "final_by_severity": dict(Counter(f.get("severity") for f in new)),
               "new_bylaws_with_finding": len({f["bylaw"] for f in new if f["bylaw"] in fresh}),
               "new_bylaws_with_high": len({f["bylaw"] for f in new if f["bylaw"] in fresh and f.get("severity") == "high"}),
               "new_bylaws_final_by_severity": dict(Counter(f.get("severity") for f in new if f["bylaw"] in fresh)),
               "calibration_extra_by_severity": dict(Counter(f.get("severity") for f in new if f["bylaw"] in cal)),
               "not_in_force_found": len(gone)})
    ev = load(REV / "lawgroup_eval.json") or {}
    if ev:
        st["calibration_recall"] = ev.get("recall")
        st["per_bylaw_tokens"] = ev.get("per_bylaw")
    stats["lawgroup_review"] = st
    return new


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if not n:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return (round(max(0.0, c - h), 3), round(min(1.0, c + h), 3))


def strata_stats(rows: list[dict], adj: dict, reviewed: set, final: list[dict], needs) -> dict:
    """Rates per stratum, over bylaws whose every finding that needs a decision has one."""
    picks = load(REV / "scale_bylaws.json")
    pop = load(REV / "scale_population.json") or {}
    stratum = {p["eli"]: p.get("stratum", "risk") for p in picks}
    open_ = {r["bylaw"] for r in rows if needs(r["finding"]) and r["key"] not in adj}
    # bylaws the reviewer found repealed or lapsed are not part of the in-force population
    gone = set()
    for f in (REV / "scale_out").glob("S*.json"):
        for x in load(f):
            if x.get("category") == "none" and re.match(r"\s*(?:Lapsed|Not reviewed because the bylaw is repealed|Repealed)",
                                                         x.get("explanation") or "", re.I):
                gone.add(x.get("bylaw"))
    gone |= set(not_in_force_now()) & set(stratum)
    reviewed = reviewed - gone
    out = {}
    for s in sorted(set(stratum.values())):
        done = {b for b in reviewed if stratum.get(b) == s and b not in open_}
        fin = [f for f in final if f["bylaw"] in done]
        k_any = len({f["bylaw"] for f in fin})
        k_mh = len({f["bylaw"] for f in fin if f.get("severity") in ("medium", "high")})
        k_hi = len({f["bylaw"] for f in fin if f.get("severity") == "high"})
        n = len(done)
        d = {"picked": sum(1 for v in stratum.values() if v == s),
             "reviewed": sum(1 for b in reviewed if stratum.get(b) == s), "complete": n,
             "with_finding": k_any, "with_medium_or_high": k_mh, "with_high": k_hi,
             "ci_any": wilson(k_any, n), "ci_medium_or_high": wilson(k_mh, n), "ci_high": wilson(k_hi, n)}
        gone_s = sum(1 for b in gone if stratum.get(b) == s)
        d["not_in_force"] = gone_s
        frame = None
        if s == "random_old" and pop:      # older (pre-2015) bylaws the catalogue holds in force (select_old.py)
            frame = pop.get("old_frame") or pop.get("with_law_pre2015", 0)
        if s == "random" and pop:
            # sampling frame: the random draw came from bylaws then cached, i.e. almost only 2015+ (29 of 30);
            # older bylaws catalogued since are sampled apart (random_old)
            pre = pop.get("with_law_pre2015", 0)
            frame = pop.get("with_law", 0) - pre - pop.get("risk", 0)
            d["outside_frame_pre2015"] = pre
        if frame:
            # reviewers found some catalogue "in force" bylaws repealed or lapsed: scale the frame by the share
            # actually in force, so the projection counts bylaws in force today
            rev_s = d["reviewed"]
            share = rev_s / (rev_s + gone_s) if rev_s + gone_s else 1.0
            base = round(frame * share)
            d["frame"], d["in_force_share"], d["in_force_share_ci"] = frame, round(share, 3), wilson(rev_s, rev_s + gone_s)
            d["population"] = base
            for key, k in (("any", k_any), ("medium_or_high", k_mh), ("high", k_hi)):
                lo, hi = wilson(k, n)
                d[f"projected_{key}"] = [round(lo * base), round(k / n * base) if n else 0, round(hi * base)]
        out[s] = d
    return out


def dedupe(final: list[dict], c: Counter) -> list[dict]:
    # the matcher misses some pairs (same defect, different wording): merge them within a bylaw
    def akey(f):
        return {re.sub(r"\s+", "", m).lower() for m in re.findall(r"čl\.\s*(\d+\.?\s?[a-z]?)", f.get("bylaw_provision") or "")}
    merged: list[dict] = []
    for f in sorted(final, key=lambda f: (SEV.get(f.get("severity"), 3), CONF.get(f.get("confidence"), 3))):
        dup = next((g for g in merged if g["bylaw"] == f["bylaw"] and g.get("category") == f.get("category")
                    and akey(g) & akey(f) and (g.get("law_provision") or "")[:40] == (f.get("law_provision") or "")[:40]), None)
        if dup:
            dup.setdefault("merged", []).append(f["key"])
            if "one reviewer" in dup["basis"] and "one reviewer" in f["basis"]:
                dup["basis"] = "two reviewers (worded differently) + adjudicator"
            continue
        merged.append(f)
    c[("merged_duplicates", "")] = len(final) - len(merged)
    return merged


def findings_md(final: list[dict]) -> list[str]:
    by = defaultdict(list)
    for f in final:
        by[f["bylaw"]].append(f)
    out = []
    for b in sorted(by, key=lambda b: (min(SEV.get(f.get("severity"), 3) for f in by[b]), b)):
        fs = sorted(by[b], key=lambda f: (SEV.get(f.get("severity"), 3), CONF.get(f.get("confidence"), 3)))
        out.append(f"\n### {fs[0]['title']} (NN {b})\n")
        for f in fs:
            out.append(f"- `{f.get('key')}` **{f.get('severity')}, {f.get('confidence')}, {f.get('category')}** ({f['basis']}). "
                       f"{md_escape(f.get('bylaw_provision'))} vs {md_escape(f.get('law_provision'))}.  ")
            if f.get("one_line"):
                out.append(f"  {md_escape(f['one_line'])}  ")
            out.append(f"  {md_escape(f.get('reason'))}  ")
            out.append(f"  Bylaw: »{md_escape(f.get('bylaw_quote'))}«  ")
            if f.get("law_quote"):
                out.append(f"  Law: »{md_escape(f.get('law_quote'))}«")
    return out


def appendix_a(final: list[dict], scale: list[dict] | None = None, lawgroup: list[dict] | None = None) -> str:
    out = ["# Appendix A. Bylaws checked against their laws, the Ustav and EU law\n",
           "Quotes are exact NN text. Confidence: sigurno = the text shows it; argument = a serious "
           "argument a court could accept; pitanje = open question.\n",
           "\n## A1. Pilot: two independent reviewers per bylaw\n",
           "Each finding was reported by both reviewers, or by one and then confirmed by an adjudicator "
           "who tried to refute it.\n"]
    out += findings_md(final)
    if scale:
        out += ["\n## A2. Scaled review: one reviewer per bylaw, every finding adjudicated\n",
                "Only findings an adjudicator confirmed after trying to refute them are listed.\n"]
        out += findings_md(scale)
    if lawgroup:
        out += ["\n## A3. Law-grouped review: one reviewer (lighter model) per law, medium and high findings adjudicated\n",
                "Bylaws grouped by their parent law. Only findings an adjudicator confirmed after trying to refute "
                "them are listed; findings already listed in A1 or A2 for the same provision are left out.\n"]
        out += findings_md(lawgroup)
    return "\n".join(out) + "\n"


def appendix_b(stats: dict) -> str:
    out = ["# Appendix B. Laws in force: verified defects\n",
           "Candidates found by detectors over all laws in force, then verified one by one against NN acts "
           "(the act that introduced the wording, and every later amendment). Only CONFIRMED and FIXED_LATER "
           "are listed; the precision of each detector is in the report.\n"]
    names = {"verdicts_eu": "B1. Citations of EU acts", "verdicts_lawtext": "B2. Text defects (references, duplicates, typos, retroactivity)",
             "verdicts_descr": "B3. References to laws that no longer exist", "verdicts_bodies": "B4. Abolished bodies and repealed laws"}
    stats["law_verification"] = {}
    for f, name in names.items():
        v = load(REV / f"{f}.json")
        cnt = Counter(x["verdict"] for x in v)
        stats["law_verification"][f] = dict(cnt)
        if f == "verdicts_bodies":      # BZ010+ are "zombie laws": errors in our catalogue, not in the law (Appendix D1)
            stats["law_verification"][f] = dict(Counter(x["verdict"] for x in v if x["id"] < "BZ010"))
            stats["catalogue_zombies"] = dict(Counter(x["verdict"] for x in v if x["id"] >= "BZ010"))
        out.append(f"\n## {name}\n\nChecked {len(v)}: " + ", ".join(f"{k} {n}" for k, n in cnt.most_common()) + "\n")
        if f == "verdicts_bodies":
            out.append(f"Of these, {sum(stats['catalogue_zombies'].values())} checked whether a law our catalogue held in force "
                       f"had in fact been repealed; {stats['catalogue_zombies'].get('CONFIRMED', 0)} had been. Those are errors in our data, not in "
                       "the legislation, and not counted as defects in the report (see Appendix D1). They are the items "
                       "below whose explanation says the host law was repealed.\n")
        for x in sorted([x for x in v if x["verdict"] in ("CONFIRMED", "FIXED_LATER")],
                        key=lambda x: (x["verdict"] != "CONFIRMED", SEV.get(x.get("severity"), 3))):
            fixed = f" Fixed by {x['fixed_by']}." if x.get("fixed_by") else ""
            out.append(f"- **{x['verdict']}, {x.get('severity')}**: NN {x.get('eli_source')} {md_escape(x.get('article'))}. "
                       f"{md_escape(x.get('explanation'))}{fixed}  \n  »{md_escape(x.get('quote'))}«")
    side = [x for x in load(REV / "verdicts_h" / "side.json") if x["row"] != 12]   # row 12 = our data, not the law
    cnt = Counter(x["verdict"] for x in side)
    stats["law_verification"]["side"] = dict(cnt)
    out.append("\n## B5. Defects noticed in passing by reviewers (verified separately)\n\nChecked "
               f"{len(side)}: " + ", ".join(f"{k} {n}" for k, n in cnt.most_common()) + "\n")
    for x in sorted([x for x in side if x["verdict"] in ("CONFIRMED", "FIXED_LATER")],
                    key=lambda x: (SEV.get(x.get("severity"), 3), x["row"])):
        out.append(f"- **{x['verdict']}, {x.get('severity')}**: NN {x['eli']} {md_escape(x['where'])} ({md_escape(x['act'])}). "
                   f"Intended: {md_escape(x['intended'])}. {md_escape(x['reason'])}  \n  »{md_escape(x['quote'])}«")
    return "\n".join(out) + "\n"


OK_VERDICTS = ("CONFIRMED", "CONFIRMED_ORPHAN", "CONFIRMED_OVERDUE", "FIXED_LATER")


def verdict_items(packs: list[str], stats_key: str, stats: dict) -> tuple[list[dict], Counter]:
    rows, cnt = [], Counter()
    for p in packs:
        v = load(REV / "verdicts_h" / f"{p}.json")
        cnt.update(x["verdict"] for x in v)
        rows += [{**x, "_pack": p} for x in v]
    n = sum(cnt.values())
    ok = sum(cnt[k] for k in OK_VERDICTS)
    stats.setdefault("verified_checks", {})[stats_key] = {**dict(cnt), "checked": n, "true_positive": ok,
                                                         "precision": round(ok / n, 3) if n else None,
                                                         "ci": wilson(ok, n)}
    return rows, cnt


def verdict_lines(rows: list[dict], eli_key: str) -> list[str]:
    out = []
    for x in sorted([x for x in rows if x["verdict"] in OK_VERDICTS],
                    key=lambda x: (x["verdict"] == "FIXED_LATER", SEV.get(x.get("severity"), 3), str(x.get(eli_key)))):
        extra = "".join(f" {lab} {x[k]}." for k, lab in (("deadline", "Deadline"), ("gap", "Gap"),
                                                        ("fixed_by", "Fixed by"), ("decision", "Decision")) if x.get(k))
        where = " ".join(str(x[k]) for k in ("law_eli", "article") if x.get(k))
        out.append(f"- **{x['verdict']}, {x.get('severity')}**: NN {x.get(eli_key)}{(' (' + where + ')') if where else ''}. "
                   f"{md_escape(x.get('one_line') or '')} {md_escape(x.get('explanation'))}{extra}  \n"
                   f"  »{md_escape(x.get('quote'))}«")
    return out


def appendix_c(stats: dict) -> str:
    out = ["# Appendix C. Constitutional Court decisions and retroactive laws\n",
           "Candidates from the operative points of all Constitutional Court decisions in NN (annulments, "
           "deadlines for the legislator, warnings) and from a scan of all laws in force for retroactive "
           "application; each verified against the decision's reasons and the later NN acts.\n"]
    dec = load(ROOT / "hier" / "out" / "usrh_decisions.json")
    cand = load(ROOT / "hier" / "out" / "usrh_candidates.json")
    retro = load(ROOT / "hier" / "out" / "law_retro.json")
    if dec:
        s = {"decisions_parsed": len(dec), "with_annulments": sum(1 for d in dec if d.get("annulments")),
             "annulments": sum(len(d.get("annulments") or []) for d in dec),
             "with_deferred_lapse": sum(1 for d in dec if d.get("lapse")),
             "with_warning": sum(1 for d in dec if d.get("warning")),
             "candidates": dict(Counter(c.get("check") for c in cand)), "retroactive_law_candidates": len(retro)}
        stats["usrh_scan"] = s
        out.append(f"Scan: {s['decisions_parsed']} decisions and rulings parsed; {s['with_annulments']} annul "
                   f"something ({s['annulments']} annulments), {s['with_deferred_lapse']} defer the lapse to give the "
                   f"legislator time, {s['with_warning']} carry a warning to the legislator. Candidates: "
                   + ", ".join(f"{k} {v}" for k, v in s["candidates"].items())
                   + f"; laws with a dated retroactive entry or application: {s['retroactive_law_candidates']}.\n")
    for packs, key, name in ((["ustav_0"], "ustav_gaps_retro", "C1. Annulled laws not replaced in time; retroactive provisions"),
                             (["ustav_1"], "ustav_warnings", "C2. Court warnings (U4) and whether the legislator acted"),
                             (["ustav_2"], "ustav_bylaws_reenacted", "C3. Annulled bylaws: was the annulled rule re-enacted?"),
                             (["ustav_3"], "ustav_laws_reenacted", "C4. Annulled law provisions: was the annulled rule re-enacted?")):
        rows, cnt = verdict_items(packs, key, stats)
        if not rows:
            out.append(f"\n## {name}\n\nNot yet verified.\n")
            continue
        out.append(f"\n## {name}\n\nChecked {sum(cnt.values())}: " + ", ".join(f"{k} {n}" for k, n in cnt.most_common()) + "\n")
        out += verdict_lines(rows, "act")
    return "\n".join(out) + "\n"


def appendix_e(stats: dict) -> str:
    out = ["# Appendix E. Mechanical checks of bylaws: verified samples\n",
           "Each detector ran over the whole bylaw catalogue; a sample of its candidates (highest tier first) "
           "was verified by hand against NN. Precision = share of candidates that were real (confirmed, or "
           "real but fixed later), with a 95% Wilson interval. Only real items are listed.\n"]
    for packs, key, name in ((["h1_0", "h1_1"], "H1", "E1. H1: bylaws a law requires that were never adopted (deadline passed)"),
                             (["h2_0", "h2_1", "h2_2"], "H2", "E2. H2: bylaws whose law was repealed (orphans; overdue survivals)"),
                             (["h6"], "H6", "E3. H6: bylaws citing a repealed law as their basis"),
                             (["hx_0"], "H3_H4", "E4. H3/H4: no authorising article; retroactive entry or application"),
                             (["hx_1"], "bodies", "E5. Tasks given to abolished bodies or old ministry names"),
                             (["hx_2"], "H3_H4_old", "E6. H3/H4 among older bylaws (pre-2015) catalogued later: random 30 of 56")):
        rows, cnt = verdict_items(packs, key, stats)
        if not rows:
            out.append(f"\n## {name}\n\nNot yet verified.\n")
            continue
        s = stats["verified_checks"][key]
        out.append(f"\n## {name}\n\nChecked {s['checked']}: " + ", ".join(f"{k} {n}" for k, n in cnt.most_common())
                   + f". Precision {s['precision']:.0%} (95% CI {s['ci'][0]:.0%}–{s['ci'][1]:.0%}).\n")
        out += verdict_lines(rows, "eli")
    return "\n".join(out) + "\n"


def appendix_d(stats: dict) -> str:
    ov = load(ROOT / "hier" / "catalog_overrides.json")
    att = load(ROOT / "hier" / "out" / "attached_amendments.json")
    out = ["# Appendix D. Our data: corrections and limits\n",
           "\n## D1. Laws our catalogue had wrongly marked in force (or repealed)\n"]
    for k, v in sorted(ov.get("not_in_force", {}).items()):
        out.append(f"- not in force: `{k}`: {v}")
    for k, v in sorted(ov.get("in_force", {}).items()):
        out.append(f"- in force: `{k}`: {v}")
    out.append(f"\n## D2. Amendments attached by citation\n\n{len(att.get('attached', []))} amendments whose title names no "
               f"catalogued law (renamed laws, misspelt titles) were attached to the law their first instruction cites; "
               f"{len(att.get('unresolved', []))} remain unresolved (mostly acts of laws from before 1991).\n")
    stats["catalogue"] = {"overrides_not_in_force": len(ov.get("not_in_force", {})), "overrides_in_force": len(ov.get("in_force", {})),
                          "attached": len(att.get("attached", [])), "unresolved": len(att.get("unresolved", []))}
    return "\n".join(out) + "\n"


def summary(f: dict) -> str:
    s = (f.get("one_line") or "").strip()
    if not s:
        s = re.split(r"(?<=[.;])\s", (f.get("reason") or "").strip(), maxsplit=1)[0]
    return s[:400]


def write_lists(rows: list[dict], T: dict) -> None:
    """high_findings.md (one line per high-severity finding) and all_findings.csv (every confirmed bylaw finding,
    for spreadsheets), both linking each bylaw to its page in Narodne novine."""
    import csv
    nn = "https://narodne-novine.nn.hr/eli/sluzbeni/"
    rows = sorted(rows, key=lambda f: ([int(p) for p in f["bylaw"].split("/")], f["key"]))
    hi = [f for f in rows if f.get("severity") == "high"]
    L = ["# High-severity confirmed bylaw findings", "",
         f"{len(hi):,} findings in {len({f['bylaw'] for f in hi}):,} bylaws, oldest bylaw first. Quotes and full reasons: "
         "[appendix_A_bylaws.md](appendix_A_bylaws.md) (search for the key); every finding in one table: "
         "[all_findings.csv](all_findings.csv). Confidence: sigurno = the text shows it; argument = a serious legal "
         "argument; pitanje = an open question.", "",
         "| Key | NN | Bylaw | Provision | Confidence | Finding |", "|---|---|---|---|---|---|"]
    for f in hi:
        cells = [f["key"], f"[{f['bylaw']}]({nn}{f['bylaw']})", f.get("title") or T.get(f["bylaw"], ""),
                 (f.get("bylaw_provision") or "").split(" (")[0], f.get("confidence") or "", summary(f)]
        L.append("| " + " | ".join(md_escape(c) for c in cells) + " |")
    (OUT / "high_findings.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    with (OUT / "all_findings.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["key", "severity", "confidence", "category", "bylaw_eli", "bylaw_url", "bylaw_title",
                    "bylaw_provision", "law_provision", "summary", "basis"])
        for f in rows:
            w.writerow([f["key"], f.get("severity"), f.get("confidence"), f.get("category"), f["bylaw"],
                        nn + f["bylaw"], f.get("title") or T.get(f["bylaw"], ""), f.get("bylaw_provision"),
                        f.get("law_provision"), summary(f), f.get("basis")])


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    T = titles()
    stats: dict = {}
    final = bylaw_findings(stats, T)
    scale = scale_findings(stats, T)
    lawgroup = lawgroup_findings(stats, T, final + scale)
    stats["court_annulled"] = [{k: x[k] for k in ("key", "bylaw", "provision", "case", "decided", "decision")}
                               for x in load(REV / "court_annulled.json")]
    stats["not_in_force_found_later"] = not_in_force_now()
    write_lists(final + scale + lawgroup, T)
    (OUT / "appendix_A_bylaws.md").write_text(appendix_a(final, scale, lawgroup), encoding="utf-8")
    (OUT / "final_lawgroup_findings.json").write_text(json.dumps(lawgroup, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / "final_bylaw_findings.json").write_text(json.dumps(final, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / "final_scale_findings.json").write_text(json.dumps(scale, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / "appendix_B_laws.md").write_text(appendix_b(stats), encoding="utf-8")
    (OUT / "appendix_C_ustav.md").write_text(appendix_c(stats), encoding="utf-8")
    (OUT / "appendix_D_data.md").write_text(appendix_d(stats), encoding="utf-8")
    (OUT / "appendix_E_checks.md").write_text(appendix_e(stats), encoding="utf-8")
    (OUT / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
