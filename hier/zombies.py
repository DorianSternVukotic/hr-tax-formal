"""Laws our catalogue marks in force although a later act repealed them.

Scans every cached act whose title starts with Zakon/Uredba/Odluka for repeal
clauses ("prestaje važiti", "stavlja se izvan snage") followed by a law name
and an NN citation, resolves the citation's first issue to the law whose base
act (or pročišćeni tekst) is in that issue, and keeps those flagged in force.

Output: hier/out/zombies.json   Usage: NN_OFFLINE=1 python -I -X utf8 hier/zombies.py
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
from bylaw_catalog import BASIS_RX, mkind, mname, nn_issues, stem_set  # noqa: E402
from vacatio import pub_date  # noqa: E402

import nn  # noqa: E402
import parse  # noqa: E402
from build_all import law_rx  # noqa: E402

REPEAL = re.compile(r"(?:prestaj\w+\s+važiti|prestaje\s+važenje|stavlja\w*\s+se\s+izvan\s+snage|prestaju\s+se\s+primjenjivati|"
                    r"prestaje\s+se\s+primjenjivati)(?P<body>.{0,2500})", re.I | re.S)


def main() -> None:
    laws = C.load_laws()
    live = {l["slug"] for l in C.in_force_laws()}
    at = defaultdict(list)
    for l in laws:
        for e in [l["base"]] + list(l.get("pt") or []):
            y, i, _ = e.split("/")
            at[(int(y), int(i))].append(l)
    rows = [json.loads(x) for x in (C.ROOT / "data" / "nn_index.jsonl").read_text(encoding="utf-8").splitlines()]
    out = {}
    for r in rows:
        if not r["title"].lower().startswith(("zakon", "uredba", "odluka o proglašenju zakona")):
            continue
        try:
            h = nn.html(r["eli"])
        except FileNotFoundError:
            continue
        act = parse.parse_act(h, r["eli"])
        pub = pub_date(h)
        for a in act["articles"]:
            for p in a["paras"]:
                for m in REPEAL.finditer(p):
                    # the repealed names come before the next sentence that is not part of the list
                    body = re.split(r"(?<=\.)\s+(?=[A-ZČĆĐŠŽ])", m.group("body"))[0] if len(m.group("body")) > 600 else m.group("body")
                    for b in BASIS_RX.finditer(body):
                        if not mkind(b).startswith("zakon"):
                            continue
                        iss = nn_issues(b.group("nn"))
                        if not iss:
                            continue
                        want = stem_set(mname(b))
                        for L in at.get(iss[0], []):
                            if L["slug"] not in live or L["base"] == r["eli"]:
                                continue
                            sc = len(want & stem_set(L["title"])) / max(1, len(want | stem_set(L["title"])))
                            if sc < 0.5 or not law_rx(L).search(b.group(0)):
                                continue   # the clause must name this law exactly, not a similar one in the same issue
                            # a clause that only repeals single articles ("članak 5. Zakona o X prestaje važiti")
                            pre = p[max(0, m.start() - 120):m.start()] + body[:b.start()]
                            partial = bool(re.search(r"\b(?:član\w*|odredb\w*|stav\w*|točk\w*|dio|glav\w*)\b", pre[-160:], re.I))
                            k = L["slug"]
                            if k in out and not out[k]["partial"]:
                                continue
                            out[k] = {"slug": k, "title": L["title"], "base": L["base"], "repealed_in": r["eli"],
                                      "repealing_title": r["title"], "published": pub, "art": a["num"], "partial": partial,
                                      "score": round(sc, 2), "clause": p[:600]}
    res = sorted(out.values(), key=lambda x: (x["partial"], x["slug"]))
    C.write("zombies.json", res)
    print(len(res), "laws flagged in force but named in a later repeal clause;", sum(not x["partial"] for x in res), "whole-law")
    for x in res[:60]:
        print(("PART " if x["partial"] else "") + x["slug"], "<-", x["repealed_in"], x["repealing_title"][:70])


if __name__ == "__main__":
    main()
