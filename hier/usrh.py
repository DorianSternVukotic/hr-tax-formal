"""Constitutional Court (Ustavni sud) decisions vs the legislator and the
bylaw-makers.

For every cached decision or ruling published in NN, the operative part (the
roman-numbered points before "Obrazloženje") is parsed for
  * annulments: "ukida se / ukidaju se / poništava se ... članak N stavak M
    Zakona o X (»Narodne novine«, broj ...)" or a whole act;
  * the date the annulled provisions lapse ("prestaju važiti 31. prosinca
    2008.") and later extensions ("Produljuje se rok ... Novi rok ...");
  * warnings and orders ("upozorava se", "nalaže se").

Checks (all candidates, to verify by hand):
  U1 lapsed_without_replacement: the Court postponed the lapse to give the
     legislator (or the bylaw-maker) time, the date has passed, and no act of
     the law's family (amendment, new law of the same name) was published
     between the decision and the date.
  U2 reenacted: an amending act or a successor act published after the
     decision contains text very similar to the annulled provision.
  U3 corpus_not_applied: our consolidated text still shows the annulled
     provision (consolidator gap; not a finding about the law).
  U4 warning: a warning or order to the Sabor / Vlada, with the acts of the
     law's family published after it.

Output: hier/out/usrh_decisions.json, hier/out/usrh_candidates.json
Usage: NN_OFFLINE=1 python -I -X utf8 hier/usrh.py
"""
from __future__ import annotations

import difflib
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
from bylaw_catalog import BASIS_RX, Index, base_title, mkind, mname, nn_issues, stem_set  # noqa: E402
from vacatio import pub_date  # noqa: E402

import nn  # noqa: E402
import parse  # noqa: E402

ROMAN = re.compile(r"^\s*(?:[IVX]{1,5})\.\s+")
OPHEAD = re.compile(r"^\s*(?:o\s*d\s*l\s*u\s*k\s*[ua]|r\s*j\s*e\s*š\s*e\s*n\s*j\s*e)\s*$", re.I)
# "Ukida se članak 5. ..." and "Pokreće se postupak ... te se ukidaju članci 6. i 8. ..."
ANNUL = re.compile(r"(?:\b(?:ukida|ukidaju|poništava|poništavaju)\s+se\b|\bse\s+(?:ukida|ukidaju|poništava|poništavaju)\b)"
                   r"(?P<rest>.{0,1500})", re.I | re.S)
LAPSE = re.compile(r"prestaj\w*\s+(?:važiti|važenje\w*|s\s+važenjem)\s*(?:s\s+danom|danom|dana|s)?\s*(?P<rest>.{0,120})", re.I | re.S)
NEWDL = re.compile(r"(?:Novi\s+rok|rok\s+odgode)[^.]{0,120}?(?P<d>\d{1,2}\.\s*[a-zčćđšž]+\s+\d{4})", re.I)
WARN = re.compile(r"\b(?:upozorava\s+se|nalaže\s+se|upućuje\s+se\s+upozorenje)\b", re.I)
CASE = re.compile(r"U\s*-\s*[IVX]+[A-Z]?\s*-\s*\d+\s*/\s*\d{4}")
ART = re.compile(r"\bčlan\w*\s+(\d+(?:\.?\s?[a-z](?![a-zčćđšž]))?)\.?(?P<st>\s*stav\w*\s+(?:\d+\.?(?:\s*,\s*|\s+i\s+)?)+)?"
                 r"(?P<tk>\s*točk\w*\s+(?:\d+\.?(?:\s*,\s*|\s+i\s+)?)+)?", re.I)


def operative(h: str) -> list[str]:
    b = parse.blocks(h)
    j = next((i for i, (_, t) in enumerate(b) if OPHEAD.match(t)), None)
    if j is None:
        return []
    out = []
    for _, t in b[j + 1:]:
        if re.match(r"\s*Obrazloženje", t, re.I):
            break
        if ROMAN.match(t):
            out.append(t.strip())
        elif out and not re.match(r"^\s*\d+\.\s", t):
            out[-1] += " " + t.strip()
        elif out:
            break
    return out


def units(text: str) -> list[dict]:
    out = []
    for m in ART.finditer(text):
        art = parse.norm_artnum(m.group(1).replace(" ", "")).rstrip(".")
        st = re.findall(r"\d+", m.group("st") or "")
        tk = re.findall(r"\d+", m.group("tk") or "")
        out.append({"art": art, "stavci": st, "tocke": tk})
    return out


def sim(a: str, b: str) -> float:
    a, b = re.sub(r"\s+", " ", a.lower()).strip(), re.sub(r"\s+", " ", b.lower()).strip()
    if not a or not b:
        return 0.0
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def best_window(old: str, txt: str) -> float:
    """Best similarity of old with any window of txt of about its length."""
    if len(txt) < 0.5 * len(old):
        return sim(old, txt) if txt else 0.0
    return max((sim(old, txt[i:i + len(old) + 40]) for i in range(0, max(1, len(txt) - len(old) + 1), 40)), default=0.0)


def bylaw_reenacted(d: dict, an: dict, base: dict, idx: "Index") -> list[dict]:
    """Annulled bylaw provisions that come back in a later bylaw of (nearly) the same title, or in an amendment."""
    eli = an["act_eli"][0]
    try:
        act = parse.parse_act(nn.html(eli), eli)
    except FileNotFoundError:
        return []
    olds = []
    for u in an["units"]:
        a = next((a for a in act["articles"] if parse.norm_artnum(a["num"]) == u["art"]), None)
        if not a:
            continue
        txt = " ".join(filter(None, (C.unit_text(a, s) for s in u["stavci"]))) if u["stavci"] else " ".join(a["paras"])
        if len(txt) >= 80:
            olds.append((u, txt))
    if an["whole_act"] or not olds:
        return []
    want = stem_set(base_title(act["title"] or ""))
    succ = []
    for r in idx.rows:
        if key(r["eli"]) <= key(d["eli"]):
            continue
        t = stem_set(base_title(r["title"]))
        if want and t and len(want & t) / len(want | t) >= 0.6:
            succ.append(r["eli"])
    out = []
    for u, old in olds:
        best = (0.0, None, None)
        for e in succ:
            try:
                h = nn.html(e)
            except FileNotFoundError:
                continue
            for a in parse.parse_act(h, e)["articles"]:
                s = best_window(old, " ".join(a["paras"]))
                if s > best[0]:
                    best = (s, e, a["num"])
        if best[0] >= 0.85:
            out.append({**base, "check": "U2_reenacted_bylaw", "unit": u, "similarity": round(best[0], 3),
                        "in_act": best[1], "article": best[2], "annulled_text": old[:400],
                        "successors_checked": len(succ)})
    return out


def key(e: str) -> tuple[int, int, int]:
    return tuple(int(x) for x in e.split("/"))  # type: ignore[return-value]


def unit_text_at(slug: str, date: str, u: dict) -> str | None:
    act = C.law_text(slug, date)
    if not act:
        return None
    a = next((a for a in act["articles"] if parse.norm_artnum(a["num"]) == u["art"]), None)
    if not a:
        return None
    if u["stavci"]:
        parts = [C.unit_text(a, s, u["tocke"][0] if u["tocke"] and len(u["stavci"]) == 1 else None) for s in u["stavci"]]
        return " ".join(p for p in parts if p) or None
    return " ".join(a["paras"])


def family(idx: Index, slug: str) -> list[str]:
    l = idx.law_by_slug[slug]
    fam = [l["base"]] + list(l.get("pt") or []) + list(l.get("amendments") or [])
    nxt = l.get("superseded_by")
    seen = {slug}
    while nxt and nxt not in seen:   # successor laws of the same name, and their amendments
        seen.add(nxt)
        n = idx.law_by_slug.get(nxt)
        if not n:
            break
        fam += [n["base"]] + list(n.get("pt") or []) + list(n.get("amendments") or [])
        nxt = n.get("superseded_by")
    return sorted(set(fam), key=key)


def parse_decision(r: dict, idx: Index) -> dict | None:
    try:
        h = nn.html(r["eli"])
    except FileNotFoundError:
        return None
    ops = operative(h)
    d = {"eli": r["eli"], "title": r["title"], "cases": CASE.findall(r["title"]),
         "decided": C.parse_date(r["title"]), "published": pub_date(h), "points": ops,
         "annulments": [], "lapse": None, "extension": None, "warning": [p for p in ops if WARN.search(p)]}
    for p in ops:
        m = NEWDL.search(p)
        if m and re.search(r"[Pp]roduljuje\s+se", " ".join(ops)):
            d["extension"] = C.parse_date(m.group("d"))
        m = LAPSE.search(p)
        if m and not ANNUL.search(p):
            d["lapse"] = C.parse_date(m.group("rest")) or ("on_publication" if re.search(r"objav", m.group("rest")) else
                                                           "on_decision" if re.search(r"donošenj", m.group("rest")) else None)
        for a in ANNUL.finditer(p):
            rest = a.group("rest")
            b = BASIS_RX.search(rest)
            if not b:
                continue
            kind = mkind(b)
            issues = nn_issues(b.group("nn"))
            pre = rest[:b.start()]
            us = units(pre)
            prefix = "zakon" if kind.startswith("zakon") else None
            elis = idx.resolve(kind, mname(b), issues[:1], prefix) if issues else []
            slug = next((idx.law_of[e] for e in elis if e in idx.law_of), None)
            if not slug and issues and kind.startswith("zakon"):
                # amended laws are often cited by their amendments: try every cited issue
                for yi in issues:
                    for e in idx.resolve(kind, mname(b), [yi], prefix):
                        slug = slug or idx.law_of.get(e)
            part = re.search(r"u\s+dijelu\s+koji\s+glasi\s*[:»\"„]+([^«\"“]{1,300})", rest)
            d["annulments"].append({"kind": kind, "name": mname(b)[:200], "nn": [f"{n}/{y}" for y, n in issues][:12],
                                    "act_eli": elis[:1], "law_slug": slug, "units": us, "whole_act": not us and not part,
                                    "in_part": part.group(1).strip() if part else None, "text": (a.group(0)[:400])})
    return d


def main() -> None:
    idx = Index()
    rows = [r for r in idx.rows if r["title"].lower().startswith(("odluka ustavnog suda", "rješenje ustavnog suda"))]
    decs = [d for d in (parse_decision(r, idx) for r in rows) if d]
    C.write("usrh_decisions.json", decs)
    print(len(rows), "USRH acts in the index;", len(decs), "cached and parsed;",
          sum(bool(d["annulments"]) for d in decs), "with annulments")
    pubs: dict[str, str | None] = {}

    def pub(e: str) -> str | None:
        if e not in pubs:
            try:
                pubs[e] = pub_date(nn.html(e))
            except FileNotFoundError:
                pubs[e] = None
        return pubs[e]

    bases = {l["base"] for l in idx.laws}
    # later extensions of a deadline, keyed by case number
    ext = {}
    for d in decs:
        if d["extension"]:
            for c in d["cases"]:
                ext[re.sub(r"\s+", "", c)] = d["extension"]
    cands = []
    for d in decs:
        dl = d["lapse"]
        for c in d["cases"]:
            dl = ext.get(re.sub(r"\s+", "", c), dl)
        for an in d["annulments"]:
            base = {"decision": d["eli"], "cases": d["cases"], "decided": d["decided"], "published": d["published"],
                    "act": an["name"], "act_kind": an["kind"], "nn": an["nn"], "law_slug": an["law_slug"],
                    "act_eli": an["act_eli"], "units": an["units"], "whole_act": an["whole_act"], "in_part": an["in_part"]}
            fam = family(idx, an["law_slug"]) if an["law_slug"] else []
            if an["kind"].startswith("zakon"):
                # a new law of (nearly) the same name also answers the decision
                want = stem_set(re.sub(r"^o\s+izmjen\w*(?:\s+i\s+dopun\w*)?\s+zakona\s+", "", an["name"].lower()))
                for l in idx.laws:
                    t = stem_set(l["title"])
                    if want and len(want & t) / len(want | t) >= 0.6 and l["base"] not in fam \
                            and key(l["base"]) > key(d["eli"]):
                        fam = sorted(set(fam) | {l["base"]} | set(l.get("amendments") or []), key=key)
            after = [e for e in fam if d["published"] and (pub(e) or "") > d["published"]]
            if dl and re.match(r"\d{4}-", dl) and d["published"] and dl > d["published"] and dl < C.TODAY:
                before_dl = [e for e in after if (pub(e) or "9999") <= dl]
                if an["law_slug"] and not before_dl:
                    cands.append({**base, "check": "U1_lapsed_without_replacement", "lapse": dl,
                                  "family_after": [(e, pub(e)) for e in after[:6]]})
            if not an["law_slug"] and an["act_eli"] and not an["kind"].startswith("zakon"):
                cands += bylaw_reenacted(d, an, base, idx)
                continue
            if not an["law_slug"] or not d["published"]:
                continue
            for u in an["units"] or []:
                old = unit_text_at(an["law_slug"], d["decided"] or d["published"], u)
                if not old or len(old) < 60:
                    continue
                now = unit_text_at(an["law_slug"], C.TODAY, u)
                if now and sim(old, now) > 0.97:
                    cands.append({**base, "check": "U3_corpus_not_applied", "unit": u, "text": old[:400]})
                best = (0.0, None, None)
                for e in after:
                    try:
                        h = nn.html(e)
                    except FileNotFoundError:
                        continue
                    if e in bases:   # a new law: compare with its own articles
                        for a in parse.parse_act(h, e)["articles"]:
                            s = best_window(old, " ".join(a["paras"]))
                            if s > best[0]:
                                best = (s, e, f"novi zakon, članak {a['num']}")
                        continue
                    am = parse.parse_amending(h, e)
                    for a in am["articles"]:
                        for it in a["items"]:
                            pay = it.get("payload")
                            if not pay:
                                continue
                            s = best_window(old, " ".join(t for _, t in pay))
                            if s > best[0]:
                                best = (s, e, it["text"][:300])
                if best[0] >= 0.8:
                    cands.append({**base, "check": "U2_reenacted", "unit": u, "similarity": round(best[0], 3),
                                  "in_act": best[1], "instruction": best[2], "annulled_text": old[:400]})
        if d["warning"]:
            cands.append({"decision": d["eli"], "cases": d["cases"], "decided": d["decided"], "published": d["published"],
                          "check": "U4_warning", "points": d["warning"][:3]})
    C.write("usrh_candidates.json", cands)
    print(Counter(c["check"] for c in cands))


if __name__ == "__main__":
    main()
