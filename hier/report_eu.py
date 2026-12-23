"""Results of the review against EU law, from the adjudicators' decisions and the hostile test.

A second look (out_R) replaces the first adjudicator's UNSURE. A finding the hostile tester weakened is printed with his
narrower wording, and one he knocked down is dropped from the final list. hier/review/eu_final.json may set by hand, per key:
    {"severity": "...", "same_as": "<key>", "drop": "<why>"}

Output: hier/out/report/final_eu_findings.json, eu_findings.csv, eu_stats.json, appendix_F_eu.md
Usage:  python -I -X utf8 hier/report_eu.py     (run before hier/report_main.py)
"""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "hier"), str(ROOT / "hier" / "review")]
import eu_hostile  # noqa: E402
import eu_text  # noqa: E402
from report_tables import titles  # noqa: E402

REV, OUT = ROOT / "hier" / "review", ROOT / "hier" / "out" / "report"
NN = "https://narodne-novine.nn.hr/eli/sluzbeni/"
SEV = ("high", "medium", "low")
KINDS = {"eu_contra": "Croatian rule contradicts the EU rule", "eu_missing": "EU rule not found in Croatian law",
         "eu_goldplating": "Extra condition the EU act does not allow", "eu_free_movement": "Seat, residence or nationality condition",
         "eu_penalties": "Penalty missing or too low", "eu_stale": "Rule or reference overtaken by newer EU law",
         "eu_direct": "Croatian text repeats or changes a directly applicable regulation"}


def load(p: Path, default=None):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def num(key: str) -> list[int]:
    return [int(x) for x in re.findall(r"\d+", key)]


def main() -> None:
    dec, hand = eu_hostile.decisions(), load(REV / "eu_final.json", {})
    test = {r["key"]: r for p in (REV / "eu_hostile").glob("out_H*.json") for r in load(p)}
    batches, T = load(REV / "eu_batches.json"), titles()
    reviewed = sorted((p.stem for p in (REV / "eu_out").glob("E*.json")), key=num)
    raw = [x for b in reviewed for x in load(REV / "eu_out" / f"{b}.json") if x.get("category") != "none"]
    final, dropped, same = [], [], []
    for k in sorted(dec, key=num):
        r, h, t = dec[k], hand.get(k, {}), test.get(k, {})
        if r["verdict"] != "CONFIRMED":
            continue
        if h.get("drop") or t.get("result") == "FALLS":
            dropped.append(k)
            continue
        if h.get("same_as"):
            same.append(k)
            continue
        eli = (re.findall(r"(?:19|20)\d\d/\d+/\d+", str(r.get("bylaw"))) or [""])[0]
        final.append({**{f: r.get(f) for f in ("key", "category", "confidence", "bylaw_provision", "bylaw_quote", "eu_celex", "law_provision",
                                               "law_quote", "strongest_defence", "reason", "needs")},
                      "bylaw": eli, "title": T.get(eli, ""), "severity": h.get("severity") or r["severity"],
                      "one_line": t.get("fix") or r["one_line"], "tested": t.get("result"),
                      "same": [x for x in hand if hand[x].get("same_as") == k]})
    laws = {l for b in reviewed for l in batches[b]["laws"]}
    bylaws = {l for b in reviewed for l in batches[b]["bylaws"]}
    acts = {c for b in reviewed for c in batches[b]["eu"]}
    stats = {"batches": len(reviewed), "laws": len(laws), "bylaws": len(bylaws), "eu_acts": len(acts), "raw_findings": len(raw),
             "adjudicated": len(dec), "verdicts": dict(Counter(r["verdict"] for r in dec.values())),
             "tested": dict(Counter(t["result"] for t in test.values())), "dropped_after_test": dropped, "same_defect": same,
             "final": len(final), "severity": {s: sum(f["severity"] == s for f in final) for s in SEV},
             "category": dict(Counter(f["category"] for f in final).most_common()), "acts_with_findings": len({f["bylaw"] for f in final}),
             "high_not_tested": [f["key"] for f in final if f["severity"] == "high" and not f["tested"]]}
    OUT.joinpath("final_eu_findings.json").write_text(json.dumps(final, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    OUT.joinpath("eu_stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")

    with OUT.joinpath("eu_findings.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        c = csv.writer(fh, lineterminator="\n")
        c.writerow(["key", "severity", "confidence", "tested", "nn", "title", "provision", "eu_celex", "eu_provision", "kind", "finding", "link"])
        for f in final:
            c.writerow([f["key"], f["severity"], f["confidence"], f["tested"] or "", f["bylaw"], f["title"], f["bylaw_provision"], f["eu_celex"],
                        f["law_provision"], KINDS.get(f["category"], f["category"]), f["one_line"], NN + f["bylaw"]])

    L = ["# Appendix F. Croatian acts checked against EU law\n",
         f"{len(final)} confirmed findings in {stats['acts_with_findings']} acts. Read with the limits in REPORT.md: the reviewers and adjudicators are "
         "language models, a \"missing\" rule means that it was not found in our cache of Narodne novine, and only the EU acts and judgments named in a "
         "finding were read for it. *Tested* = an adjudicator acting as counsel for the state also tried to knock the finding down; where he "
         "narrowed it, his wording is printed. This is research, not legal advice.\n"]
    by = defaultdict(list)
    for f in final:
        by[f["bylaw"]].append(f)
    rank = {s: i for i, s in enumerate(SEV)}
    for eli in sorted(by, key=lambda e: (min(rank[f["severity"]] for f in by[e]), num(e))):
        fs = sorted(by[eli], key=lambda f: (rank[f["severity"]], num(f["key"])))
        L.append(f"\n## {fs[0]['title'] or 'NN ' + eli} ([NN {eli}]({NN}{eli}))\n")
        for f in fs:
            tested = {"SURVIVES": ", tested: stands", "WEAKENED": ", tested: narrowed"}.get(f["tested"], "")
            L.append(f"**{f['key']}** {f['severity']}, {f['confidence']}{tested}. {KINDS.get(f['category'], f['category'])}. {f['one_line']}\n")
            if f["bylaw_quote"]:
                L.append(f"- Croatian text, {f['bylaw_provision']}: »{f['bylaw_quote']}«")
            else:
                L.append(f"- Croatian text: {f['bylaw_provision']}")
            L.append(f"- EU text, {f['law_provision']} (CELEX {f['eu_celex']})" + (f": »{f['law_quote']}«" if f["law_quote"] else ""))
            L.append(f"- Strongest defence: {f['strongest_defence']}\n")
    OUT.joinpath("appendix_F_eu.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(stats, ensure_ascii=False, indent=1))
    unknown = sorted(c for c in acts if not eu_text.file_of(c))
    print("no title for", sorted({f["bylaw"] for f in final if not f["title"]}), "| EU acts without a text:", unknown)


if __name__ == "__main__":
    main()
