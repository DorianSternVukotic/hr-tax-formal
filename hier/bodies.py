"""References, in laws in force, to state bodies that no longer exist under
that name: former ministry names, and bodies a law abolished or merged
("prestaje s radom", "pripaja se", "ukida se", "preuzima ... poslove ...").

Ministry names: every name that occurs in NN titles of the form
"... unutarnjem ustrojstvu Ministarstva X" (1990-2026) and in the laws on the
organisation of the state administration; current names: Zakon o ustrojstvu i
djelokrugu tijela državne uprave (2020) as in force today.

Output: hier/out/bodies.json  Usage: NN_OFFLINE=1 python -I -X utf8 hier/bodies.py [laws|bylaws]
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

import nn  # noqa: E402
import parse  # noqa: E402

HEAD = re.compile(r"\bMinistarstv(?:o|a|u|om|ima|ima)\s+((?:[a-zčćđšž]+(?:,|\s+i)?\s+){0,9}[a-zčćđšž]+)")
ABOLISH = re.compile(
    r"(?P<who>(?:Agencij\w+|Zavod\w*|Državn\w+\s+zavod\w*|Ured\w*|Državn\w+\s+ured\w*|Središnj\w+\s+državn\w+\s+ured\w*|"
    r"Fond\w*|Državn\w+\s+uprav\w+|Uprav\w+|Direkcij\w+|Centar\w*|Centr\w+|Institut\w*|Hrvatsk\w+\s+(?:agencij|zavod|centar|centr|institut|fond)\w*)"
    r"(?:\s+(?:[a-zčćđšžA-ZČĆĐŠŽ]+(?:,)?|i|za|u|na|te)){1,12}?)"
    r"\s*(?:\([^)]{0,80}\)\s*)?(?:,\s*)?(?:prestaje\s+s\s+radom|prestaje\s+postojati|prestaje\s+djelovati|se\s+ukida|ukida\s+se|"
    r"pripaja\s+se|se\s+pripaja|se\s+spaja|spaja\s+se|prestaje\s+s\s+obavljanjem)", re.S)


def tails_from_titles() -> set[str]:
    out = set()
    for line in (C.ROOT / "data" / "nn_index.jsonl").read_text(encoding="utf-8").splitlines():
        t = json.loads(line)["title"]
        m = re.search(r"ustrojstvu\s+Ministarstva\s+(.+)$", t, re.I)
        if m:
            out.add(re.sub(r"\s+", " ", m.group(1)).strip(" .").lower())
    return out


def current_tails() -> set[str]:
    cur = C.law_text("ustrojstvu-i-djelokrugu-tijela-drzavne-uprave-2020")
    out = set()
    for a in cur["articles"][:4]:
        for p in a["paras"]:
            m = re.match(r"^[–\-\d.\s]*Ministarstvo\s+(.+?)[,.;]?$", p.strip())
            if m and len(m.group(1)) < 90 and not re.match(r"(?:obavlja|provodi|sudjeluje|u\s+suradnji)", m.group(1)):
                out.add(m.group(1).lower())
    return out


def abolished_bodies() -> list[dict]:
    """Bodies that a law (any act in the cache, any year) says cease to exist or merge."""
    rows = [json.loads(l) for l in (C.ROOT / "data" / "nn_index.jsonl").read_text(encoding="utf-8").splitlines()]
    out = []
    for r in rows:
        if not r["title"].lower().startswith(("zakon", "uredba")):
            continue
        try:
            a = parse.parse_act(nn.html(r["eli"]), r["eli"])
        except FileNotFoundError:
            continue
        for art in a["articles"]:
            for p in art["paras"]:
                for m in ABOLISH.finditer(p):
                    who = re.sub(r"\s+", " ", m.group("who")).strip(" ,")
                    if len(who.split()) < 3 or re.search(r"\b(?:donosi|donese|donijet\w*|će|rješenj\w*|kojim|može|zaprimi|"
                                                         r"utvrdi|osnovan\w*|sudski|registar|nastavlja|ukinuti|odlučiti|a)\b",
                                                         who, re.I):
                        continue
                    who = re.sub(r"^(?:Agencij|Zavod|Ured|Centr|Fond|Uprav|Direkcij|Institut)\w*", lambda m: m.group(0), who)
                    out.append({"eli": r["eli"], "title": r["title"], "art": art["num"], "body": who, "text": p[:500]})
    return out


def body_rx(name: str) -> re.Pattern:
    w = name.split()
    head = re.escape(w[0][:max(4, len(w[0]) - 3)]) + r"\w*"
    if len(w) > 1 and w[0].lower().startswith(("državn", "hrvatsk", "središnj")):
        head += r"\s+" + re.escape(w[1][:max(4, len(w[1]) - 3)]) + r"\w*"
        rest = w[2:]
    else:
        rest = w[1:]
    return re.compile(head + r"\s+" + r"\s+".join(re.escape(x) for x in rest), re.I)


def main(scope: str) -> None:
    allt = tails_from_titles()
    cur = current_tails()
    allt |= cur
    print(len(allt), "ministry name tails;", len(cur), "current")
    gone = abolished_bodies()
    print(len(gone), "abolition clauses")
    names = Counter(g["body"] for g in gone)
    if scope == "laws":
        docs = [(l["slug"], l["title"], C.law_text(l["slug"])) for l in C.in_force_laws()]
    else:
        cat = json.loads((C.OUT / "bylaws.json").read_text(encoding="utf-8"))
        from bylaw_checks import current
        docs = [(c["eli"], c["title"], current(c["eli"])[0]) for c in cat
                if c["role"] == "base" and c["status"] in ("in_force?", "superseded?")]
    out = []
    pubs = {}
    for g in gone:
        pubs.setdefault(g["body"], []).append(g["eli"])
    gone_rx = [(b, body_rx(b)) for b in names]
    for key, title, act in docs:
        if not act:
            continue
        for a in act["articles"]:
            for st, _, p in C.labelled(a["paras"]):
                for m in HEAD.finditer(p):
                    tail = m.group(1).lower()
                    best = max((t for t in allt if tail.startswith(t) and (len(tail) == len(t) or not tail[len(t)].isalpha())),
                               key=len, default=None)
                    if best and best not in cur:
                        out.append({"doc": key, "title": title, "art": a["num"], "stavak": st, "kind": "old_ministry",
                                    "name": "Ministarstvo " + best, "quote": p[max(0, m.start() - 150):m.end() + 100]})
                for b, rx in gone_rx:
                    if rx.search(p) and not re.search(r"prestaj\w*\s+s\s+radom|pripaj|preuzim|pravn\w+\s+sljednik", p, re.I):
                        # the abolition clause itself and handover provisions are not stale references
                        if key in [g["eli"] for g in gone if g["body"] == b]:
                            continue
                        out.append({"doc": key, "title": title, "art": a["num"], "stavak": st, "kind": "abolished_body",
                                    "name": b, "abolished_by": pubs[b][:3], "quote": p[:400]})
    C.write(f"bodies_{scope}.json", out)
    C.write("abolished_bodies.json", gone)
    print(Counter(o["kind"] for o in out), len({o["doc"] for o in out}), "documents")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "laws")
