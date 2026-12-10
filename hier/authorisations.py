"""Extract, from every law in force, (1) the authorisations to issue bylaws in
the current text and (2) the deadlines for issuing or aligning bylaws set in
the base act and in every amending act, plus (3) clauses that keep bylaws
under an older law alive ("ostaju na snazi do ...").

Output: hier/out/authorisations.json, hier/out/deadlines.json, hier/out/survivals.json
Usage:  python -I -X utf8 hier/authorisations.py
"""
from __future__ import annotations

import re
import sys
import time
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

import nn  # noqa: E402
import parse  # noqa: E402

INSTR = r"(?:pravilnik\w*|uredb\w*|naredb\w*|naput\w*|metodologij\w*|tarif\w*|pravila|pravilima)"
VERB = r"(?:propis\w*|donos\w*|donij\w*|donese\w*|utvrđ\w*|utvrdi\w*|uređuj\w*|uredi\w*|određ\w*|odredi\w*)"
AUTH_RX = re.compile(rf"\b{INSTR}\b[^.;]{{0,200}}?\b{VERB}|\b{VERB}\b[^.;]{{0,200}}?\b{INSTR}\b", re.I)
OPTIONAL_RX = re.compile(r"\bmo(?:že|gu|gla|gao)\b", re.I)
ISSUER_RX = re.compile(r"\b(ministar\w*(?:\s+nadležn\w+\s+za\s+[^,.;]{3,80})?|vlad\w+(?:\s+republike\s+hrvatske)?|ravnatelj\w*|"
                       r"agencij\w*|hrvatsk\w+\s+narodn\w+\s+bank\w*|hanf\w*|upravn\w+\s+vijeć\w*|"
                       r"(?:glavn\w+\s+)?državn\w+\s+\w+|zavod\w*|ured\w*\s+za\s+\w+|pravobranitelj\w*|komor\w*)", re.I)
NUM = {"jedan": 1, "jednog": 1, "jednoga": 1, "jedne": 1, "dva": 2, "dvaju": 2, "dvije": 2, "tri": 3, "triju": 3,
       "četiri": 4, "pet": 5, "šest": 6, "sedam": 7, "osam": 8, "devet": 9, "deset": 10, "jedanaest": 11,
       "dvanaest": 12, "petnaest": 15, "osamnaest": 18, "dvadeset": 20, "trideset": 30, "četrdeset": 40,
       "četrdesetpet": 45, "pedeset": 50, "šezdeset": 60, "devedeset": 90, "sto": 100, "stotinu": 100,
       "sto dvadeset": 120, "sto osamdeset": 180, "dvadeset četiri": 24, "trideset šest": 36}
DEADLINE_RX = re.compile(
    r"(?:u\s+roku\s+od|najkasnije\s+u\s+roku\s+od|u\s+roku\s+do|najkasnije\s+(?:u\s+roku\s+)?od)\s+"
    r"(?P<n>\d+|[a-zčćđšž]+(?:\s+[a-zčćđšž]+)?)\s*(?:\(\s*\d+\s*\)\s*)?"
    r"(?P<u>dan\w*|mjesec\w*|godin\w*)\s+od\s+(?:dana\s+)?(?P<frm>stupanja\s+na\s+snagu|objave|početka\s+primjene)", re.I)
DATE_DL_RX = re.compile(r"(?:najkasnije\s+)?do\s+(\d{1,2}\.\s*[a-zčćđšž]+\s+\d{4})", re.I)
BYLAW_WORD = re.compile(r"\b(?:pravilnik\w*|propis\w*|uredb\w*|naredb\w*|naput\w*|metodologij\w*|pravila|podzakonsk\w*|provedben\w*)", re.I)
ENACT = re.compile(r"\b(?:donij\w*|donos\w*|donese\w*|usklad\w*|uskladi\w*|izradi\w*|izrad\w*)", re.I)
SURVIVE = re.compile(r"ostaj\w+\s+na\s+snazi|nastavlj\w+\s+se\s+primjenjivati|primjenjuj\w+\s+se\s+do\s+stupanja|"
                     r"primjenjivat\s+će\s+se\s+do", re.I)


def num(s: str) -> int | None:
    s = s.strip().lower()
    if s.isdigit():
        return int(s)
    if s in NUM:
        return NUM[s]
    first = s.split()[0]
    return NUM.get(first)


def add(d: str, n: int, unit: str) -> str:
    y, m, dd = map(int, d.split("-"))
    u = unit.lower()
    if u.startswith("dan"):
        return (date(y, m, dd) + timedelta(days=n)).isoformat()
    months = n * (12 if u.startswith("godin") else 1)
    y2, m2 = divmod(m - 1 + months, 12)
    y2 += y
    m2 += 1
    for day in (dd, 30, 29, 28):
        try:
            return date(y2, m2, day).isoformat()
        except ValueError:
            continue
    return f"{y2:04d}-{m2:02d}-28"


def art_refs(text: str) -> list[str]:
    """Article numbers referred to with 'ovoga Zakona' context, e.g. ['7', '12.a']."""
    out = []
    for m in re.finditer(r"\bčlan\w*\s+", text, re.I):
        pos, got = m.end(), []
        while True:
            u = UNIT.match(text, pos)
            if not u:
                break
            got.append(u.group(1) + ("." + u.group(2) if u.group(2) else ""))
            pos = u.end()
        tail = text[pos:pos + 40].lower()
        if re.match(r"\s*(?:zakona|uredbe|pravilnika|direktive|uredbe)\s+o\b|\s*(?:zakona|propisa)\s+kojim", tail):
            continue  # another act
        out += got
    return list(dict.fromkeys(out))


UNIT = re.compile(r"(\d+)\.([a-z])?(?![a-zčćđšž])\.?(?:\s*stav\w*\s+\d+\.(?:\s*(?:,|i)\s*\d+\.)*)?"
                  r"(?:\s*točk\w*\s+\d+\.(?:\s*(?:,|i)\s*\d+\.)*)?\s*(?:,|\bi\b|\bte\b|\bčlan\w*)?\s*", re.I)


def amended_target(amend: dict, art_num: str) -> str | None:
    """Base-law article that article art_num of an amending act changes or adds."""
    for a in amend.get("articles", []):
        if parse.norm_artnum(a["num"]) != parse.norm_artnum(art_num):
            continue
        for it in a.get("items", []):
            t = it["text"]
            # "članku 54. stavku 2." must give '54', not '54s': a letter suffix is a single letter
            m = re.search(r"dodaj\w*\s+se\s+(?:novi\s+)?član\w*\s+(\d+(?:\.?\s?[a-z](?![a-zčćđšž]))?)", t, re.I) or \
                re.search(r"član\w*\s+(\d+(?:\.?\s?[a-z](?![a-zčćđšž]))?)", t, re.I)
            if m:
                return parse.norm_artnum(m.group(1).replace(" ", "")).rstrip(".")
    return None


def scan_deadlines(act: dict, src: dict, law: dict, amend: dict | None) -> list[dict]:
    out = []
    start = src.get("in_force") or src.get("published")
    for a in act.get("articles", []):
        for st, tk, p in C.labelled(a.get("paras", [])):
            if not (BYLAW_WORD.search(p) and ENACT.search(p)):
                continue
            for m in DEADLINE_RX.finditer(p):
                n = num(m.group("n"))
                if not n or not start:
                    continue
                base_from = src.get("published") if m.group("frm").lower().startswith("objav") else start
                refs = art_refs(p)
                targets = [amended_target(amend, r) for r in refs] if amend else refs
                out.append({"slug": law["slug"], "law": law["title"], "act": src["eli"], "act_title": src.get("title"),
                            "role": src.get("role"), "art": a["num"], "stavak": st, "n": n, "unit": m.group("u"),
                            "from": m.group("frm"), "start": base_from,
                            "deadline": add(base_from, n, m.group("u")),
                            "refs": refs, "targets": [t for t in targets if t], "generic": not refs,
                            "issuer": [x.lower() for x in ISSUER_RX.findall(p)][:3], "text": p[:600]})
            for m in DATE_DL_RX.finditer(p):
                d = C.parse_date(m.group(1))
                if not d:
                    continue
                refs = art_refs(p)
                targets = [amended_target(amend, r) for r in refs] if amend else refs
                out.append({"slug": law["slug"], "law": law["title"], "act": src["eli"], "act_title": src.get("title"),
                            "role": src.get("role"), "art": a["num"], "stavak": st, "n": None, "unit": "date",
                            "from": None, "start": start, "deadline": d, "refs": refs,
                            "targets": [t for t in targets if t], "generic": not refs,
                            "issuer": [x.lower() for x in ISSUER_RX.findall(p)][:3], "text": p[:600]})
    return out


def scan_survivals(act: dict, src: dict, law: dict) -> list[dict]:
    out = []
    for a in act.get("articles", []):
        for st, tk, p in C.labelled(a.get("paras", [])):
            if SURVIVE.search(p) and BYLAW_WORD.search(p):
                out.append({"slug": law["slug"], "law": law["title"], "act": src["eli"], "role": src.get("role"),
                            "art": a["num"], "stavak": st, "in_force": src.get("in_force"),
                            "nn_refs": re.findall(r"\b(?:br\.|broj)?\s*(\d{1,3}/\d{2,4})", p)[:40], "text": p[:1500]})
    return out


def scan_auth(act: dict, law: dict) -> list[dict]:
    out = []
    for a in act.get("articles", []):
        for st, tk, p in C.labelled(a.get("paras", [])):
            for sent in re.split(r"(?<=[.;])\s+(?=[A-ZČĆĐŠŽ(])", p):
                m = AUTH_RX.search(sent)
                if not m:
                    continue
                pre = sent[:m.end()]
                out.append({"slug": law["slug"], "law": law["title"], "art": a["num"], "stavak": st, "tocka": tk,
                            "optional": bool(OPTIONAL_RX.search(pre)),
                            "instrument": re.search(INSTR, sent, re.I).group(0).lower(),
                            "issuer": [x.lower() for x in ISSUER_RX.findall(sent)][:3], "text": sent[:500]})
    return out


def main() -> None:
    t0 = time.time()
    auths, dls, survs = [], [], []
    live = C.in_force_laws()
    for n, law in enumerate(live, 1):
        act = C.law_text(law["slug"])
        if act:
            auths += scan_auth(act, law)
        for s in C.sources(law["slug"]):
            if not s.get("published") or "pročišćeni" in (s.get("title") or "").lower() or s.get("role") == "pročišćeni tekst":
                continue
            try:
                doc = nn.html(s["eli"])
                a = parse.parse_act(doc, s["eli"])
                amend = parse.parse_amending(doc, s["eli"]) if s.get("role") != "base" else None
            except Exception as e:  # cache miss or parse failure
                print("skip", s["eli"], e, file=sys.stderr)
                continue
            if amend:
                # only the amending act's own provisions, not quoted text of the base law
                a = {**a, "articles": [{"num": x["num"], "paras": [it["text"] for it in x.get("items", [])]}
                                       for x in amend["articles"]
                                       if not any(it["payload"] for it in x.get("items", []))]}
            dls += scan_deadlines(a, s, law, amend)
            survs += scan_survivals(a, s, law)
        if n % 100 == 0:
            print(f"{n}/{len(live)} {len(auths)} auth {len(dls)} deadlines {len(survs)} survivals {time.time() - t0:.0f}s",
                  flush=True)
    C.write("authorisations.json", auths)
    C.write("deadlines.json", dls)
    C.write("survivals.json", survs)
    print(len(auths), "auth;", Counter(a["optional"] for a in auths))
    print(len(dls), "deadlines;", sum(d["deadline"] < C.TODAY for d in dls), "passed")
    print(len(survs), "survivals")


if __name__ == "__main__":
    main()
