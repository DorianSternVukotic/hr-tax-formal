"""Ustav čl. 90 st. 3 and 4 on entry into force, for every act in the NN cache
whose title starts with a given word (default: Zakon).

st. 3: a law enters into force at the earliest on the 8th day after
publication, unless for especially justified reasons it is set to enter into
force on the first day after publication.
st. 4: laws and other regulations cannot have retroactive effect.

For each act we find the clause(s) "... stupa/stupaju na snagu ..." and classify
the start: 'danom objave' (day 0), 'N-og dana od dana objave' (day N), an
explicit date (days after publication), or something else (unparsed).

Output: hier/out/vacatio_<kind>.json   Usage: python -I -X utf8 hier/vacatio.py [zakon|bylaw]
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

import nn  # noqa: E402
import parse  # noqa: E402

ORD = [("prv", 1), ("sljedeć", 1), ("idućeg", 1), ("drug", 2), ("treć", 3), ("četvrt", 4), ("pet", 5), ("šest", 6),
       ("sedm", 7), ("osm", 8), ("devet", 9), ("deset", 10), ("petnaest", 15), ("trideset", 30)]
FORCE = re.compile(r"(?:stupa|stupaju|stupit\s+će|stupiti\s+će)\s+na\s+snagu\s+(?P<rest>.{0,200})", re.I)
WHOLE = re.compile(r"\b(?:ovaj|ova|ovo)\s+(?:zakon|pravilnik|uredba|naredba|odluka|naputak|pravila|statut|kodeks|"
                   r"poslovnik|uputa|metodologija|tarifa|standard)\w*", re.I)
BYLAW_PREFIX = ("pravilnik", "uredba", "naredba", "naputak", "uputa", "upute", "pravila", "kodeks", "metodologij",
                "tarif", "standard", "poslovnik", "statut")


def pub_date(h: str) -> str | None:
    m = re.search(r"Datum tiskanog izdanja:\s*(?:<[^>]+>\s*)*(\d{1,2})\.(\d{1,2})\.(\d{4})", h)
    return f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}" if m else None


def classify(rest: str, published: str) -> tuple[str, int | None]:
    r = rest.lower()
    if re.match(r"\s*(?:na\s+)?dan(?:om)?\s+(?:njegove\s+|njezine\s+)?objav", r):
        return "day", 0
    m = re.match(r"\s*(?P<o>[a-zčćđšž]+|\d+\.)\s*(?:\(\s*\d+\.?\s*\)\s*)?dan\w*\s+(?:od\s+(?:dana\s+)?|nakon\s+(?:dana\s+)?|po\s+)"
                 r"(?:njegove\s+|njezine\s+)?objav", r)
    if m:
        o = m.group("o").rstrip(".")
        if o.isdigit():
            return "day", int(o)
        for stem, n in ORD:
            if o.startswith(stem):
                return "day", n
        return "unparsed", None
    if re.match(r"\s*(?:dan(?:om)?\s+)?nakon\s+(?:dana\s+)?objav|\s*dan\s+poslije\s+objav", r):
        return "day", 1
    d = C.DATE_RE.search(r[:60])
    if d and re.match(r"\s*(?:dana\s+|s\s+danom\s+|danom\s+)?\d", r):
        dt = f"{int(d.group(3)):04d}-{C.MONTHS[d.group(2).lower()]:02d}-{int(d.group(1)):02d}"
        days = (date.fromisoformat(dt) - date.fromisoformat(published)).days
        return "date", days
    return "unparsed", None


def check(eli: str, title: str, kind: str) -> list[dict]:
    try:
        h = nn.html(eli)
    except FileNotFoundError:
        return [{"eli": eli, "title": title, "status": "not_cached"}]
    pub = pub_date(h)
    if not pub:
        return [{"eli": eli, "title": title, "status": "no_date"}]
    act = parse.parse_act(h, eli)
    arts = act.get("articles", [])
    out = []
    # the final articles carry the entry-into-force clause; quoted text in amending acts sits earlier
    for a in arts[-4:] if kind == "zakon" else arts:
        for st, _, p in C.labelled(a.get("paras", [])):
            for m in FORCE.finditer(p):
                pre = p[:m.start()]
                whole = bool(WHOLE.search(pre[-80:])) and not re.search(r"odredb|član", pre[-60:], re.I)
                cls, n = classify(m.group("rest"), pub)
                out.append({"eli": eli, "title": title, "published": pub, "art": a["num"], "stavak": st,
                            "whole_act": whole, "cls": cls, "days": n, "clause": p[max(0, m.start() - 120):m.end()][:400]})
    if not out:
        out.append({"eli": eli, "title": title, "published": pub, "status": "no_clause", "n_arts": len(arts)})
    return out


def verdict(c: dict) -> str | None:
    if c.get("days") is None:
        return None
    d = c["days"]
    if d < 0:
        return "retroactive_entry"       # čl. 90 st. 4
    return None   # earlier than the 8th day is allowed "zbog osobito opravdanih razloga" (st. 3)


def main(kind: str) -> None:
    rows = [json.loads(l) for l in (C.ROOT / "data" / "nn_index.jsonl").read_text(encoding="utf-8").splitlines()]
    if kind == "zakon":
        sel = [r for r in rows if r["title"].strip().lower().startswith("zakon")]
    else:
        sel = [r for r in rows if r["title"].strip().lower().startswith(BYLAW_PREFIX)]
    out = []
    for i, r in enumerate(sel, 1):
        for c in check(r["eli"], r["title"], kind):
            c["verdict"] = verdict(c)
            out.append(c)
        if i % 1000 == 0:
            print(i, len(sel), flush=True)
    C.write(f"vacatio_{kind}.json", out)
    print(Counter(c.get("status") or c["cls"] for c in out))
    print(Counter((c["verdict"], c.get("whole_act")) for c in out if c.get("verdict")))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "zakon")
