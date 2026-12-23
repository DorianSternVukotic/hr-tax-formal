"""Main text of the hierarchy report, built from hier/out/report/stats.json (run report_tables.py first),
the catalogue, the candidate lists and the token log.

Output: hier/out/report/REPORT.md   Usage: python -I -X utf8 hier/report_main.py
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "hier" / "out" / "report"
HOUT = ROOT / "hier" / "out"


def load(p: Path, default=None):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


# Same case found by two Ustav checks (missed deadline vs re-enactment): counted once.
USTAV_SAME = {"U2L_02": "U1_01", "U2L_25": "U1_03", "U2L_28": "U1_04", "U2L_35": "U1_05", "U2L_36": "U1_06",
              "U2L_41": "U1_08", "U2B_05": "U4_07"}


def ustav_unique() -> int:
    ids = set()
    for p in ("ustav_0", "ustav_1", "ustav_2", "ustav_3"):
        for x in load(ROOT / "hier" / "review" / "verdicts_h" / f"{p}.json", []) or []:
            if x["verdict"] in ("CONFIRMED", "CONFIRMED_ORPHAN", "CONFIRMED_OVERDUE", "FIXED_LATER"):
                ids.add(USTAV_SAME.get(x["id"], x["id"]))
    return len(ids)


USTAV_UNIQUE = ustav_unique()


def _recheck_high(rc: dict) -> str:
    s = load(ROOT / "hier" / "review" / "scale_adjudicate" / "recheck" / "sample.json", {}) or {}
    hi = [k for k, v in s.items() if v.get("severity") == "high"]
    lost = {d["key"] for d in rc.get("disagreements", [])}
    return (f"All {len(hi)} high-severity findings in the sample were confirmed again. " if hi and not lost & set(hi)
            else f"{sum(k not in lost for k in hi)} of {len(hi)} high-severity findings were confirmed again. ")

# Written from the verified items in Appendix C (ids in brackets).
USTAV_HIGHLIGHTS = [
    "**Deadlines never met.** The Court gave Parliament until February 2019 to replace the 1978 abortion law and "
    "until January 2020 to replace the 1977 law on public-order offences; neither has been replaced (U4_09, U4_13). "
    "It abolished the Red Cross levy on tickets from 1 May 2021 so that other funding could be arranged; none was (U1_07).",
    "**A month without electoral districts.** The 1999 districts law lapsed on 1 October 2023 under the Court's "
    "decision. The new law was published on 4 October with an entry-into-force date before publication, and after a "
    "correction took effect on 3 November 2023. From 1 October to 2 November there was no valid law on electoral "
    "districts; no election was called in that time (U1_08, U2L_41).",
    "**A village in no municipality.** Since 1 January 2009 the settlement Prekrižje Plešivičko is, by law, in no "
    "town or municipality: the Court annulled its transfer to Jastrebarsko and it was never reassigned (U1_01, U2L_02).",
    "**Annulled rules enacted again by law.** Professional and university master's degrees put on one qualification "
    "level again in 2018 and annulled a second time (U2L_25); the state's exemption from local utility fees for "
    "military sites re-enacted in the 2018 Utilities Act and annulled again (U2L_30); the 50% land-conversion fee for "
    "newly rezoned farmland against 2.5% for land already zoned, back in the 2018 Agricultural Land Act (U2L_08); a "
    "flat health levy on car-insurance premiums (5% since 2023) of the kind annulled at 7% in 2012 (U2L_13); hunting "
    "clubs made liable for all game, migratory included, after the Court asked for a fair rule (U2L_28).",
    "**Annulled rules enacted again by bylaw.** A direct school-enrolment privilege re-created twice by the minister "
    "and removed only in 2017 (U4_07, U2B_05); the 2015 artists' rulebook again denies an appeal, which only a law may "
    "do, and is still in force (U2B_20); an election-TV rule re-adopted in 2014 after two annulments (U2B_16).",
    "**Retroactive laws.** Severance pay removed in 2004 from senior officials who had left office in the first ten "
    "weeks of that year (R_18); pay supplements of court presidents frozen in 2011 by a law published a month after "
    "the freeze took effect (R_19).",
]


# Hand-picked from the EU findings that an adjudicator acting as counsel for the state could not knock down.
EU_MAIN: list[str] = ["E03-05", "E183-00", "E32-00", "E163-00", "E148-00", "E69-12", "E184-02", "E178-02",
                      "E94-01", "E178-00", "E05-09", "E103-02", "E170-00", "E21-01", "E28-00", "E76-00",
                      "E171-01", "E144-00", "E179-00"]


def eu_section(w) -> None:
    e = load(OUT / "eu_stats.json")
    if not e:
        return
    F = {f["key"]: f for f in load(OUT / "final_eu_findings.json", [])}
    v, t, sv = e["verdicts"], e["tested"], e["severity"]
    w("## Laws that carry over EU directives, checked against EU law\n")
    w(f"{n(e['laws'])} laws in force that say they transpose EU directives, with {n(e['bylaws'])} bylaws adopted under them that cite EU law, "
      f"were read against {n(e['eu_acts'])} EU acts (Croatian texts of the Publications Office, consolidated where available) in "
      f"{n(e['batches'])} batches. One reviewer on a lighter model reported {n(e['raw_findings'])} possible conflicts; an adjudicator on "
      f"the strongest model, told to refute them, decided the {n(e['adjudicated'])} rated medium or high and certain or arguable: "
      f"{n(v.get('CONFIRMED', 0))} confirmed, {n(v.get('REJECTED', 0))} rejected, {n(v.get('UNSURE', 0))} left open because a text or a "
      f"fact was missing. The same defect found twice is counted once: **{n(e['final'])} findings in {n(e['acts_with_findings'])} acts** "
      f"({n(sv['high'])} high, {n(sv['medium'])} medium, {n(sv['low'])} low).\n")
    w(f"{n(sum(t.values()))} findings (every one rated high, and some medium ones) then went to an adjudicator acting as "
      f"counsel for the state: {n(t.get('SURVIVES', 0))} stood as written, {n(t.get('WEAKENED', 0))} stood in a narrower form (that wording "
      f"is the one printed) and {n(t.get('FALLS', 0))} fell. The rest had one adjudicator only.\n")
    w("| Kind | Findings |")
    w("|---|---|")
    from report_eu import KINDS
    for k, c in e["category"].items():
        w(f"| {KINDS.get(k, k)} | {n(c)} |")
    w("")
    if EU_MAIN:
        w("The main ones that passed that test:\n")
        for k in EU_MAIN:
            f = F[k]
            assert f["tested"] in ("SURVIVES", "WEAKENED"), k
            w(f"- **{f['title']}** (NN {f['bylaw']}, {k}): {f['one_line'].strip()}")
        w("")
    w("Not covered: laws and bylaws that only implement EU regulations, and bylaws citing EU law under other laws. A \"missing\" EU rule "
      "means that it was not found in our cache; it may sit in an act we did not find. Case law was read only where a finding names it. "
      "All findings with quotes and the strongest defence: Appendix F.\n")


def pct(x: float | None) -> str:
    return "–" if x is None else f"{x:.0%}"


def ci(c) -> str:
    return f"{c[0]:.0%}–{c[1]:.0%}"


def n(x) -> str:
    return f"{x:,}" if isinstance(x, int) else str(x)


def corpus() -> dict:
    cat = load(HOUT / "bylaws.json", [])
    base = [c for c in cat if c["role"] == "base"]
    idx = [json.loads(l) for l in (ROOT / "data" / "nn_index.jsonl").read_text(encoding="utf-8").splitlines()]
    pre = ("pravilnik", "uredba", "naredba", "naputak", "pravila", "odluka", "uputa", "rješenje o", "metodologij")
    return {"index": len(idx), "bylaw_titles": sum(1 for r in idx if r["title"].strip().lower().startswith(pre)),
            "catalogued": len(cat), "base": len(base), "status": Counter(c["status"] for c in base),
            "laws_in_force": len(load(HOUT / "laws_in_force.json", []) or []) or 934}


def top_findings(k: int = 12) -> list[dict]:
    rows = [r for f in ("final_bylaw_findings.json", "final_scale_findings.json", "final_lawgroup_findings.json")
            for r in (load(OUT / f, []) or [])]
    hi = [r for r in rows if r.get("severity") == "high"]
    hi.sort(key=lambda r: ({"sigurno": 0, "argument": 1}.get(r.get("confidence"), 2), r["bylaw"]))
    seen, out = set(), []
    for r in hi:
        if r["bylaw"] in seen:
            continue
        seen.add(r["bylaw"])
        out.append(r)
    return out[:k]


def pool(checks: tuple[str, ...], key=("act", "art"), frame: bool = True) -> int:
    """frame=True: the candidate list the verified samples were drawn from (frozen before the pre-2015 bylaws
    were catalogued); frame=False: the current list."""
    f = HOUT / ("bylaw_candidates_frame.json" if frame else "bylaw_candidates.json")
    c = load(f, []) or load(HOUT / "bylaw_candidates.json", []) or []
    return len({tuple(x.get(i) for i in key) for x in c if x["check"] in checks})


def pool_note(checks, key) -> str:
    a, b = pool(checks, key), pool(checks, key, frame=False)
    if a == b:
        return ""
    if b < a:
        return (f" With all older (pre-2015) bylaws catalogued, the detector now flags {n(b)}: some required bylaws "
                f"turned up among the older acts, so the projection above leans higher still.")
    return (f" Since all older (pre-2015) bylaws were catalogued, the detector flags {n(b)} (not verified; "
            f"the projection covers only the {n(a)} the sample was drawn from).")


def main() -> None:
    s = load(OUT / "stats.json", {})
    tok = load(HOUT / "token_usage.json", {}) or {}
    cp = corpus()
    br, sr = s.get("bylaw_review", {}), s.get("scale_review", {})
    st = sr.get("strata", {})
    vc = s.get("verified_checks", {})
    L = []
    w = L.append
    w("# Hierarchy of norms in Croatian legislation: a corpus-wide check\n")
    w("Research report, not legal advice. The findings are a reading of the texts published in Narodne novine by "
      "language models, checked as described under Method and Limits; they can be wrong. Nothing here has been sent "
      "to any authority. To report an error, open an issue with the form 'Prijava greške u nalazu' (English is welcome).\n")
    w("## What was checked\n")
    w("The order Ustav > international treaties and EU law > zakoni > podzakonski propisi, over the whole "
      f"Narodne novine corpus in our cache ({n(cp['index'])} acts indexed). Five questions:\n")
    w("1. Do bylaws stay within their laws, the Ustav and EU law? (semantic review by reviewers who read both texts)")
    w("2. Are the bylaws a law requires actually adopted, on time? Do bylaws outlive the law they rest on? (mechanical checks H1–H6, verified by sample)")
    w("3. Do laws cite EU acts correctly, and are their own texts internally sound? (detectors, verified by sample)")
    w("4. Did the legislator and issuers comply with Constitutional Court decisions? Are laws retroactive? (all decisions in NN, verified)")
    w("5. When a law is replaced, what happens to the acts that depended on it? (H2/H6)\n")
    st_b = cp["status"]
    w(f"Bylaw catalogue: {n(cp['catalogued'])} bylaw acts parsed ({n(cp['base'])} base acts: "
      f"{n(st_b.get('in_force?', 0))} apparently in force, {n(st_b.get('repealed', 0))} repealed, "
      f"{n(st_b.get('superseded?', 0))} probably superseded, {n(st_b.get('expired_year', 0))} spent annual acts). "
      f"Laws in force after catalogue corrections: {cp['laws_in_force']}.\n")

    w("## Main results\n")
    if br:
        w(f"- **Pilot review, {br.get('bylaws')} bylaws chosen for risk**, two independent reviewers each, disputed and "
          f"high-severity items adjudicated: {br.get('final')} defects stand "
          f"({br.get('final_by_severity', {}).get('high', 0)} high, {br.get('final_by_severity', {}).get('medium', 0)} medium, "
          f"{br.get('final_by_severity', {}).get('low', 0)} low).")
    if sr:
        fs = sr.get("final_by_severity", {})
        pend = sum(v for k, v in sr.items() if k.startswith('pending'))
        w(f"- **Scaled review, {sr.get('bylaws')} more bylaws** (one reviewer each; every finding rated certain or arguable, "
          f"and every high one, adjudicated): {sr.get('final')} confirmed ({fs.get('high', 0)} high, "
          f"{fs.get('medium', 0)} medium, {fs.get('low', 0)} low)"
          + (f"; {pend} findings still awaiting adjudication." if pend else ". Questions the reviewer only raised "
             f"(rated 'pitanje', low or medium) were not adjudicated and are not counted: "
             f"{sr.get('not_adjudicated:pitanje', 0)} of them."))
        rc = load(ROOT / "hier" / "review" / "scale_adjudicate" / "recheck" / "compare.json")
        if rc and rc.get("rechecked"):
            from report_tables import wilson
            lo, hi = wilson(rc["still_confirmed"], rc["rechecked"])
            w(f"  - Blind re-check: {rc['rechecked']} confirmed findings drawn at random (stratified by severity) went to a "
              f"fresh adjudicator who did not see the first verdict; {rc['still_confirmed']} were confirmed again "
              f"({rc['still_confirmed'] / rc['rechecked']:.0%}, 95% CI {lo:.0%}–{hi:.0%}), {rc['same_severity']} with the same severity. "
              + _recheck_high(rc) +
              "Counts of confirmed findings should be read with that margin; the re-check rejected only close calls "
              "(e.g. whether a rule falls under the 'način' the law delegates).")
    LABEL = {"random": "random stratum (bylaws published from 2015)", "risk": "risk stratum",
             "random_old": "older random stratum (bylaws published before 2015)"}
    for name in ("random", "random_old", "risk"):
        d = st.get(name)
        if not d or not d.get("complete"):
            continue
        w(f"  - {LABEL[name]}: {d['with_finding']}/{d['complete']} fully adjudicated bylaws have at least one confirmed defect "
          f"(95% CI {ci(d['ci_any'])}); {d['with_medium_or_high']}/{d['complete']} a medium or high one ({ci(d['ci_medium_or_high'])}); "
          f"{d['with_high']}/{d['complete']} a high one ({ci(d['ci_high'])}).")
        if d.get("population"):
            pa, pm, ph = d["projected_any"], d["projected_medium_or_high"], d["projected_high"]
            gone = d.get("not_in_force", 0)
            w(f"    Of the {d['reviewed'] + gone} bylaws drawn, {gone} turned out repealed or lapsed although the catalogue "
              f"held them in force (share in force {d['in_force_share']:.0%}, 95% CI {ci(d['in_force_share_ci'])}). "
              f"Projected to the {n(d['frame'])} catalogued bylaws of this kind, of which about {n(d['population'])} are in "
              f"force: about {n(pa[1])} with a defect ({n(pa[0])}–{n(pa[2])}), {n(pm[1])} with a medium or high one "
              f"({n(pm[0])}–{n(pm[2])}), {n(ph[1])} with a high one ({n(ph[0])}–{n(ph[2])}).")
    lg = s.get("lawgroup_review", {})
    if lg:
        fs, nf = lg.get("final_by_severity", {}), lg.get("new_bylaws_final_by_severity", {})
        rc = lg.get("calibration_recall") or {}
        pb = lg.get("per_bylaw_tokens") or {}
        pend = sum(v for k, v in lg.items() if k.startswith("pending"))
        w(f"- **Law-grouped review, {lg['bylaws']} bylaws in {lg['batches']} groups** (bylaws grouped by parent law, "
          f"read in risk order; one reviewer on a lighter model, an adjudicator for every medium or high finding and "
          f"every claim that a bylaw is no longer in force). {lg['calibration']} had been reviewed before and served "
          f"to calibrate; {lg['new']} were new. Of the new ones, {lg['new_not_in_force']} turned out repealed or lapsed; "
          f"of the {lg['new_in_force_reviewed']} in force, {lg['new_bylaws_with_finding']} have a confirmed defect "
          f"({lg['new_bylaws_with_high']} a high one): {nf.get('high', 0)} high and {nf.get('medium', 0)} medium findings. "
          f"On the calibration bylaws it confirmed {sum(lg.get('calibration_extra_by_severity', {}).values())} defects the earlier "
          f"rounds had missed ({lg.get('calibration_extra_by_severity', {}).get('high', 0)} high)."
          + (f" {pend} findings still await adjudication." if pend else ""))
        if rc:
            h, m = rc.get("high", {}), rc.get("medium", {})
            w(f"  - Against the earlier confirmed findings on the calibration bylaws it found again {h.get('confirmed_again')} of "
              f"{h.get('reference')} high and {m.get('confirmed_again')} of {m.get('reference')} medium ones (its reviewer had "
              f"spotted {h.get('found_by_reviewer')} and {m.get('found_by_reviewer')}; the first filter left the medium ones it was "
              f"unsure of unadjudicated, since changed). Both pipelines miss defects: neither count is a ceiling."
              + (f" Cost: about {pb['new_review'] / 1e6 + pb['new_adjudication'] / 1e6:.1f}M tokens per bylaw against "
                 f"{pb['old_review'] / 1e6 + pb['old_adjudication'] / 1e6:.1f}M for the scaled review." if pb else ""))
    gone = s.get("not_in_force_found_later") or {}
    dropped = sr.get("dropped_not_in_force:", 0) + br.get("dropped_not_in_force:", 0)
    if dropped:
        w(f"  - Correction: {dropped} findings of the earlier rounds were dropped because the law-grouped review found "
          f"their bylaw no longer in force (e.g. the Judicial Academy rules, 2023/81/1285, lapsed on 1.9.2026 when "
          f"2026/77/904 deleted their legal basis).")
    ca = s.get("court_annulled") or []
    if ca:
        w(f"  - Correction: {len(ca)} confirmed finding{'s' if len(ca) != 1 else ''} dropped because the Constitutional "
          f"Court had already annulled the provision relied on ("
          + "; ".join(f"{x['key']}, {x['provision']} of {x['bylaw']}, {x['case']} of {x['decided']}" for x in ca)
          + "). The decisions had been missing from the NN cache; after they were fetched, every finding's bylaw was "
          f"matched against all cached Court decisions and the matches were read.")
    for key, label, checks in (("H1", "bylaws a law requires, never adopted after the deadline", ("H1_deadline_missed", "H1_no_bylaw_at_all")),
                               ("H2", "bylaws resting on a repealed law (orphans, or kept by a transitional clause past its deadline)", ("H2_orphan",)),
                               ("H6", "bylaws citing a repealed law as their basis", ("H6_stale_law",)),
                               ("H3_H4", "bylaws with no authorising article, or retroactive", ("H3_no_authorisation", "H4_retroactive_application", "H4_retroactive_entry"))):
        d = vc.get(key)
        if not d or not d.get("checked"):
            continue
        p = pool(checks, ("act", "art") if key == "H1" else ("eli",))
        if key == "H1":
            k = d.get("CONFIRMED", 0)
            from report_tables import wilson
            lo, hi = wilson(k, d["checked"])
            w(f"- **H1: {label}.** Of {d['checked']} verified candidates, {k} are still missing and "
              f"{d.get('FIXED_LATER', 0)} were adopted late (precision for 'still missing' {pct(k / d['checked'])}, "
              f"95% CI {lo:.0%}–{hi:.0%}). The detector flags {n(p)} law provisions with a passed deadline; about "
              f"{n(round(p * k / d['checked']))} bylaws would still be missing ({n(round(p * lo))}–{n(round(p * hi))}), "
              f"an upper estimate because the sample took the strongest candidates first."
              + pool_note(checks, ("act", "art")))
            continue
        w(f"- **{key}: {label}.** {d['true_positive']} of {d['checked']} verified candidates real "
          f"(precision {pct(d['precision'])}, 95% CI {ci(d['ci'])}); the detector flags {n(p)} in all. "
          f"If the sample is representative, about {n(round(p * d['precision']))} are real "
          f"({n(round(p * d['ci'][0]))}–{n(round(p * d['ci'][1]))}); the sample took the strongest candidates first, so this is an upper estimate."
          + pool_note(checks, ("eli",)))
    d = vc.get("H3_H4_old")
    if d and d.get("checked"):
        w(f"  - Among the older (pre-2015) bylaws catalogued later, the detector flags {n(pool(('H3_no_authorisation', 'H4_retroactive_application', 'H4_retroactive_entry'), ('eli',), frame=False) - pool(('H3_no_authorisation', 'H4_retroactive_application', 'H4_retroactive_entry'), ('eli',)))} more "
          f"H3/H4 candidates, 56 of them on bylaws held in force. Of a random {d['checked']} of those 56, {d['true_positive']} "
          f"was real (low); most of the rest were not in force at all: spent annual or quarterly acts, or acts repealed "
          f"by a law's final provisions that our catalogue missed (Appendix E6).")
    sea = load(ROOT / "hier" / "review" / "verdicts_h" / "seafarers.json")
    if sea:
        c = sea["current"]
        w(f"  - Seafarers' contribution base (annual Naredba under Pomorski zakonik čl. 129 st. 9): the order in force "
          f"(NN {c['eli']}, for 2026) was published 24.12.2025 and applies from 1.1.2026, so it is not retroactive. "
          f"The series shows a pattern, though: 10 of the 12 orders for 2015–2026 were published 16 to 54 days after "
          f"1 January yet applied from 1 January, and every one raised the base the seafarer pays on himself "
          f"(+14% in 2024, +15% in 2025). Those orders are spent, but they still govern the 2024 and 2025 "
          f"assessments.")
    lv = s.get("law_verification", {})
    if lv:
        tot = Counter()
        for v in lv.values():
            tot.update(v)
        w(f"- **Laws in force, text and EU citations**: {tot['CONFIRMED']} confirmed defects and {tot['FIXED_LATER']} fixed later, "
          f"out of {sum(tot.values())} verified candidates (Appendix B).")
    us = s.get("usrh_scan")
    if us:
        w(f"- **Constitutional Court**: {n(us['decisions_parsed'])} decisions and rulings parsed, {us['with_annulments']} with annulments, "
          f"{us['with_warning']} with orders or warnings to the legislator (Appendix C).")
        for key, label in (("ustav_gaps_retro", "deferred annulments and retroactive laws"),
                           ("ustav_warnings", "orders and warnings"),
                           ("ustav_bylaws_reenacted", "annulled bylaw rules re-enacted"),
                           ("ustav_laws_reenacted", "annulled law rules re-enacted")):
            d = vc.get(key)
            if d and d.get("checked"):
                fl = d.get("FIXED_LATER", 0)
                w(f"  - {label}: {d['true_positive']} of {d['checked']} candidates confirmed"
                  + (f" ({d['true_positive'] - fl} still open or unremedied, {fl} fixed later)." if fl else "."))
        w(f"  - The four checks overlap (the same case seen as a missed deadline and as a re-enactment); "
          f"counted once, {USTAV_UNIQUE} distinct cases.")
    w("")
    w("## Constitutional Court: the main cases\n")
    for line in USTAV_HIGHLIGHTS:
        w(f"- {line}")
    w("")
    tf = top_findings()
    if tf:
        w("## The most serious confirmed defects (one per bylaw)\n")
        for r in tf:
            prov = (r.get("bylaw_provision") or "").split(" (")[0].split(";")[0]
            w(f"- **{r.get('title')}** (NN {r['bylaw']}, {prov}): {(r.get('one_line') or r.get('reason') or '').strip()}")
        w("")
    eu_section(w)
    draft = OUT / "REPORT_draft_law_sections.md"
    if draft.exists():
        w(draft.read_text(encoding="utf-8").strip() + "\n")
    w("## Method\n")
    w("- **Corpus.** Every NN act in the index was cached locally; laws were consolidated from the base act and every "
      "amendment; bylaws were catalogued with their legal basis (preamble), amendments and repeals (by later bylaws, "
      "and by the final provisions of laws, including repeal lists). Status is \"apparently in force\": no repeal found.")
    w("- **Semantic review.** Reviewers read the bylaw, the cited articles of the law (with every amending act), the "
      "Ustav and, where relevant, EU law, and reported each defect with exact NN quotes, a category, a severity and a "
      "confidence. Every quote was checked by script against the NN text. Pilot: two independent reviewers per bylaw; "
      "scale: one reviewer per bylaw. An adjudicator, told to refute each finding, then decided every finding rated "
      "certain or arguable and every high-severity one; only CONFIRMED findings are counted.")
    w("- **Samples.** The risk stratum ranks in-force bylaws by the density of rights-affecting provisions (conditions, "
      "duties, fees, sanctions, deadlines) and by mechanical flags, at most three per law. The random stratum is a "
      "uniform sample of the rest published from 2015; the older random stratum is a uniform sample of those "
      "published before 2015. Only the two random strata are used for projections. A drawn bylaw that turned out "
      "repealed or lapsed was not reviewed; it counts toward the share in force, which scales each projection.")
    w("- **Mechanical checks.** Detectors over the whole catalogue (H1 missing bylaws, H2 orphans, H3 no authorisation, "
      "H4 retroactivity, H5 rules published only on websites, H6 stale legal basis); a sample of each was verified by "
      "hand, which gives the precision quoted above.")
    w("- **Severity.** high = limits a right, imposes a duty, fee or sanction, or removes a remedy without legal basis, "
      "or is retroactive to someone's detriment; medium = a real conflict of narrower effect; low = formal "
      "(wrong references, wrong NN numbers).\n")
    w("## Limits\n")
    w("- Not covered: acts outside NN (HNB and agency acts published elsewhere, municipal acts, technical rules on "
      "websites), Tehnički propisi and Programi as a class, and court practice beyond the Constitutional Court "
      "(odluke.sudovi.hr was not crawled).")
    w("- Some acts are not in our cache (mostly pre-2015 bylaws); a bylaw whose repeal is in an uncached act is "
      "wrongly counted as in force. Our consolidated law texts can miss an amendment; reviewers were told to check "
      "the amending acts themselves.")
    w("- Reviewers and adjudicators are language models working from the NN text only: no legislative history, no "
      "ministry practice, no unpublished acts. A confirmed finding is a well-founded legal argument with exact "
      "quotes, not a court ruling. In the bylaw reviews EU law was checked from the cited CELEX texts "
      "where cached, otherwise from memory and rated lower; the EU review (Appendix F) used only cached texts.")
    w("- Projections assume the verified samples are representative of their pools; samples took the strongest "
      "candidates first, so the projections lean high. The bylaw projections rest on two random samples of about 30 "
      "bylaws each, hence the wide intervals.")
    w("- The catalogue overstates how many older bylaws are in force. A bylaw counts as in force when no repeal was "
      "found, and many repeals sit in places the catalogue does not parse (a law's final provisions, a successor "
      "bylaw that does not name it) or come from the act being spent (annual and quarterly orders, one-off "
      f"measures). Of {st.get('random_old', {}).get('reviewed', 0) + st.get('random_old', {}).get('not_in_force', 0)} "
      f"older bylaws drawn at random, {st.get('random_old', {}).get('not_in_force', 0)} turned out repealed or lapsed; "
      "of 30 older H3/H4 candidates, 26 did. The projections are scaled by the share found in force.")
    w("- Severity was set by each adjudicator from one written scale, but calibration varied: some rated every fee or "
      "sanction without legal basis high, others kept close calls at medium. Treat the high/medium line as approximate.")
    w("- Known errors in our own data, found by reviewers: the consolidated Zakon o cestama missed the 2013 rewrite of "
      "čl. 71 st. 1; the consolidated Zakon o posebnim pravima predsjednika missed part of the 2013 amendment; the "
      "catalogue missed the repeal of bylaw 1993/78/1600 by the 1996 Zakon o obnovi (čl. 70) and some repeal lists in "
      "laws. Reviewers checked the NN amending acts themselves, so findings rest on the NN text, but the catalogue's "
      "in-force counts carry this error.\n")
    if tok:
        t = tok["total"]
        w("## Cost of this check (tokens)\n")
        w(f"From {tok['task_start_utc']} to {tok['as_of_utc']}: **{n(t['total'])} tokens** in {n(t['requests'])} model requests: "
          f"{n(t['cache_read_input_tokens'])} read from the prompt cache, "
          f"{n(t['input_tokens'] + t['cache_creation_input_tokens'])} new input, {n(t['output_tokens'])} output "
          f"(of which {n(t.get('thinking_tokens', 0))} thinking). Main session {n(tok['main_session']['total'])}; "
          f"{tok['subagents']['count']} sub-agents {n(tok['subagents']['total'])}. Counted from the session logs, each "
          f"request once.\n")
        w("| Work | Agents | Total tokens | Output tokens |")
        w("|---|---|---|---|")
        groups = sorted(tok.get("by_group", {}).items(), key=lambda kv: -kv[1]["total"])
        for name, g in groups[:12]:
            w(f"| {name} | {g['agents']} | {n(g['total'])} | {n(g['output_tokens'])} |")
        rest = groups[12:]
        if rest:
            w(f"| other verification ({len(rest)} kinds) | {sum(g['agents'] for _, g in rest)} | "
              f"{n(sum(g['total'] for _, g in rest))} | {n(sum(g['output_tokens'] for _, g in rest))} |")
        w("")
    w("## Appendices\n")
    w("A. Bylaws checked against laws, the Ustav and EU law (all confirmed findings, with quotes)  ")
    w("B. Laws in force: verified defects  ")
    w("C. Constitutional Court decisions and retroactive laws  ")
    w("D. Our data: corrections and limits  ")
    w("E. Mechanical checks of bylaws: verified samples  ")
    w("F. Laws and bylaws checked against EU directives (all confirmed findings, with quotes)")
    (OUT / "REPORT.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:60]))


if __name__ == "__main__":
    main()
