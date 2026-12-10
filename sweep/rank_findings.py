"""Every verified finding, ranked punchiest first.

  python -I -X utf8 sweep/rank_findings.py

Writes sweep/FINDINGS.md (grouped by effect, one entry per finding) and
sweep/FINDINGS.csv (one row per finding, for sorting).

Order:
  1. the headline items of the shareable doc, in the doc's order;
  2. the rest by what the fault does to the law (EFFECTS below, top first),
     then the more serious ones (meaning lost before clerical), then the
     longest-standing first.

A fault "in force" sits in the text in force on 3 December 2026.  Every
finding comes from the official NN publications; live ones were also checked
against zakon.hr's independent consolidation (crosscheck/zakonhr_all.json).
"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SW = ROOT / "sweep"

HEADLINE = [
    "S-C5f7f5cd3",                                  # waste-law fine, courts split
    "S-C1eb8afef",                                  # Zakon o reviziji
    "S-C2087e8b9", "S-C52690533", "S-Cbadef6d3",    # ZTK čl. 355
    "S-Cbf37281a",                                  # Zakon o vodama
    "S-C8fb2409f", "S-Cabd96c4f",                   # Zakon o lovstvu
    "S-Cbe2fdd8e", "S-Ca5ed81e1", "S-C801ed067", "S-C4bbe6fa1", "S-Cc6a530ac",
    "S-Ca5bb336e", "S-Ce409f5d5",                   # '11/03' in five laws
    "S-C3986d057", "S-C8d811b5c", "S-Cfae7bb96",    # gazette issues that never existed
    "S-Cd6b0058b",                                  # 10 % -> 12 %
]

EFFECTS = [
    ("penal", "A fine or penalty rests on a missing or wrong provision"),
    ("substantive", "A rule loses its meaning"),
    ("operative", "A power, right or duty points to a missing or wrong provision"),
    ("transitional", "A transitional or final provision points to a missing or wrong provision"),
    ("unappliable", "An amendment that could not be carried out as written"),
    ("citation", "A wrong gazette citation in the law"),
    ("database", "An error in NN's own database (ELI links, register titles)"),
    ("labels", "Duplicate or skipped numbering"),
    ("quotes", "Unbalanced quotation marks or brackets"),
    ("amending", "A wrong citation or quote in an amending act only"),
    ("fixed", "Fixed since (stood for a time, now corrected)"),
]
EFFECT_RANK = {k: i for i, (k, _) in enumerate(EFFECTS)}
PENAL = re.compile(r"novčan\w*\s+kazn\w*|kaznit\s+će\s+se|kaznom\s+zatvora", re.I)


def latest_articles(act: str, cache: dict) -> dict[str, str]:
    if act not in cache:
        vs = sorted((SW / "corpus" / act / "versions").glob("*.json"))
        arts = {}
        if vs:
            for a in json.loads(vs[-1].read_text(encoding="utf-8"))["articles"]:
                arts[a["num"].replace(".", "").lower()] = " ".join(a.get("paras", []))
        cache[act] = arts
    return cache[act]


def citing_art(f: dict, cand: dict) -> str | None:
    spec = f.get("cert") or {}
    for a in ((spec.get("citing") or {}).get("art"), cand.get("art")):
        if a:
            return str(a).replace(".", "").lower()
    m = re.match(r"čl\.\s*(\d+\.?\s?[a-z]?)", f.get("where") or "")
    return m.group(1).replace(".", "").replace(" ", "").lower() if m else None


def effect(f: dict, penal: bool) -> str:
    k, live = f["kind"], f["live"]
    if live is False:
        return "fixed"
    if k == "F3":
        return "unappliable"
    if live is None:
        return "amending"
    if k in ("REF", "STALE"):
        if penal:
            return "penal"
        if f["severity"] == "substantive":
            return "substantive"
        return "transitional" if f.get("provision") == "transitional/final" else "operative"
    if f["severity"] == "substantive":
        return "substantive"
    return {"CIT": "citation", "META": "database", "TITLE": "database", "F4": "labels", "F5": "quotes"}.get(k, "operative")


def nn_label(eli: str) -> str:
    y, n, _ = eli.split("/")
    return f"NN {n}/{y[2:]}"


def status(f: dict) -> str:
    p = f.get("period") or ""
    if f["live"] is True:
        return "in force since " + p.split("–")[0].strip()
    if f["live"] is False:
        a, _, b = p.partition("–")
        return f"stood {a.strip()} to {b.strip()}" if b else "fixed"
    return "in the amending act of " + p.split("–")[0].strip() if p else "in an amending act"


def zh_label(r: dict | None) -> str:
    if not r:
        return ""
    c, t = r.get("citing") or "", r.get("target") or ""
    if c.startswith("same"):
        s = "same words on zakon.hr"
    elif c == "differs":
        s = "zakon.hr text differs"
    elif c.startswith("law not"):
        return "not found on zakon.hr"
    else:
        s = c
    if t.startswith("agrees"):
        s += "; target agrees"
    elif t.startswith("DISAGREES"):
        s += "; zakon.hr target differs"
    return s


def main() -> None:
    findings = json.loads((SW / "findings.json").read_text(encoding="utf-8"))
    cands = {c["cid"]: c for c in json.loads((SW / "out" / "candidates.json").read_text(encoding="utf-8"))}
    zh = {r["id"]: r for r in json.loads((ROOT / "crosscheck" / "zakonhr_all.json").read_text(encoding="utf-8"))["rows"]}
    cache: dict = {}
    rows = []
    for f in findings:
        art = citing_art(f, cands.get(f.get("cid") or "", {}))
        body = latest_articles(f["act"], cache).get(art or "", "") if f["kind"] in ("REF", "STALE") else ""
        penal = bool(PENAL.search(body))
        eff = effect(f, penal)
        start = (f.get("period") or "").split("–")[0].strip()
        head = HEADLINE.index(f["id"]) if f["id"] in HEADLINE else len(HEADLINE)
        key = (head, EFFECT_RANK[eff], 0 if f["severity"] == "substantive" else 1, start or "9999", f["law"], f["where"])
        rows.append({"key": key, "f": f, "effect": eff, "penal": penal, "zh": zh_label(zh.get(f["id"]))})
    rows.sort(key=lambda r: r["key"])

    out_csv = SW / "FINDINGS.csv"
    with out_csv.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["rank", "id", "law", "provision", "what is wrong", "status", "effect", "severity", "sources", "zakon.hr"])
        for i, r in enumerate(rows, 1):
            f = r["f"]
            w.writerow([i, f["id"], f["law"], f["where"], f["summary"], status(f), dict(EFFECTS)[r["effect"]],
                        f["severity"], " ".join(nn_label(s) for s in f["sources"]), r["zh"]])

    n_live = sum(1 for r in rows if r["f"]["live"] is True)
    lines = [
        "# All verified findings, punchiest first", "",
        f"{len(rows)} findings in {len({r['f']['act'] for r in rows})} laws; {n_live} are in the text in force on "
        "3 December 2026. Every finding comes from the official Narodne novine (NN) publications. We rebuilt "
        "each law's text in force from them, since NN publishes no official consolidated text. Faults in force "
        "were then compared with zakon.hr's independent consolidation (last field of each entry).", "",
        "Order: the doc's headline items first, then by what the fault does to the law (sections below), then "
        "meaning lost before clerical, then longest-standing first. The same list as a spreadsheet: "
        "`sweep/FINDINGS.csv`. Each finding's id leads to its evidence in `sweep/findings.json`.", "",
    ]
    rank = 0
    sec = None
    for r in rows:
        rank += 1
        f = r["f"]
        s = "headline" if r["key"][0] < len(HEADLINE) else r["effect"]
        if s != sec:
            sec = s
            title = "Headline items (as ranked in the doc)" if s == "headline" else dict(EFFECTS)[s]
            cnt = sum(1 for x in rows if ("headline" if x["key"][0] < len(HEADLINE) else x["effect"]) == s)
            lines += ["", f"## {title} ({cnt})", ""]
        src = ", ".join(f"[{nn_label(e)}](https://narodne-novine.nn.hr/eli/sluzbeni/{e})" for e in f["sources"])
        meta = [status(f), f["severity"]]
        if r["zh"]:
            meta.append(r["zh"])
        lines.append(f"{rank}. **{f['law']}**, {f['where']}. {f['summary']} "
                     f"*({'; '.join(meta)}. Source: {src}. Id {f['id']}.)*")
    (SW / "FINDINGS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # data for the published page (sweep/page/index.html): one record per line
    page = SW / "page"
    page.mkdir(exist_ok=True)
    recs = []
    for i, r in enumerate(rows, 1):
        f = r["f"]
        recs.append(json.dumps({
            "n": i, "id": f["id"], "law": f["law"], "where": f["where"], "what": f["summary"],
            "status": status(f), "live": f["live"], "eff": r["effect"], "head": r["key"][0] < len(HEADLINE),
            "sev": f["severity"], "zh": r["zh"],
            "src": [[nn_label(e), f"https://narodne-novine.nn.hr/eli/sluzbeni/{e}"] for e in f["sources"]],
        }, ensure_ascii=False))
    (page / "findings.json").write_text("[\n" + ",\n".join(recs) + "\n]\n", encoding="utf-8")
    from collections import Counter
    print(Counter(r["effect"] for r in rows))
    print(f"wrote {SW / 'FINDINGS.md'} and {out_csv}: {len(rows)} findings, {n_live} in force")


if __name__ == "__main__":
    main()
