"""Pick the bylaws for the scaled semantic review (after the pilot).

Scores every base bylaw in force (hier/out/bylaws.json) by signs that it
touches rights or duties beyond procedure, plus the mechanical flags from
hier/out/bylaw_candidates.json; picks the top N, at most K per authorising
law (so one law's family of bylaws does not crowd out the rest), skipping the
pilot bylaws.

Output: hier/review/scale_bylaws.json, scale_batches.json (batches of 5)
Usage: NN_OFFLINE=1 python -I -X utf8 hier/review/select_scale.py [N] [K] [R random]
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1] / "ingest")]
import common as C  # noqa: E402
import nn  # noqa: E402
import parse  # noqa: E402

RIGHTS = {
    "condition": r"\buvjet\w*\b",
    "prohibition": r"\b(?:zabranjen\w*|ne\s+smij\w*|nije\s+dopušten\w*)\b",
    "duty": r"\b(?:dužan|dužn[aio]\w*|obvez\w+)\b",
    "fee": r"\b(?:naknad\w*|pristojb\w*|cijen\w+|tarif\w*)\b",
    "sanction": r"\b(?:kazn\w*|prekršaj\w*|oduzim\w*|oduzet\w*|sankcij\w*)\b",
    "loss": r"\b(?:prestaj\w*\s+pravo|gubi\s+pravo|gubitak\s+prava|ukida\s+se\s+pravo|odbit\w*\s+zahtjev\w*|isključ\w*)\b",
    "deadline": r"\brok\w*\s+od\s+\d+",
    "data": r"\bosobn\w+\s+podat\w*",
    "remedy": r"\b(?:žalb\w*|prigovor\w*|upravn\w+\s+spor\w*)\b",
    "web": r"\b(?:mrežn\w+\s+stranic\w*|internetsk\w+\s+stranic\w*|www\.)",
}
FLAG_W = {"H3_no_authorisation": 6, "H3_before_law": 4, "H4_retroactive_application": 8, "H4_retroactive_entry": 8,
          "H6_stale_law": 3, "H5_web": 2, "REF_internal": 1, "near_dup": 1}


SPENT_RX = re.compile(r"(?:podmjer|tip\w*\s+operacij|Programa\s+ruralnog\s+razvoja|Programa\s+za\s+pomorstvo|mjer[ea]\s+(?:M?\d|[IVX]+\.)|Operativn\w+\s+program\w*\s+za\s+pomorstvo)", re.I)


def spent(title: str) -> bool:
    """Grant schemes for a past year or a closed programme period: in force on paper, spent in practice."""
    years = [int(y) for y in re.findall(r"(?<!\d)(20[0-2]\d)(?!\d)", title)]
    return bool(years and max(years) < 2025) or bool(SPENT_RX.search(title))


def main(n: int, k: int, rnd: int = 0) -> None:
    cat = json.loads((C.OUT / "bylaws.json").read_text(encoding="utf-8"))
    flags = defaultdict(Counter)
    for c in json.loads((C.OUT / "bylaw_candidates.json").read_text(encoding="utf-8")):
        if c.get("tier") in ("A", "B") and "eli" in c:
            flags[c["eli"]][c["check"]] += 1
    live = {l["slug"] for l in C.in_force_laws()}   # bylaws resting only on repealed laws go to H2, not here
    pilot = {b["eli"] for b in json.loads((HERE / "pilot_bylaws.json").read_text(encoding="utf-8"))}
    rows = []
    for c in cat:
        if c["role"] != "base" or c["status"] not in ("in_force?",) or c["eli"] in pilot:
            continue
        if not c["title"].lower().startswith(("pravilnik", "uredba", "naredba", "naputak", "pravila", "odluka")):
            continue
        if spent(c["title"]):
            continue
        try:
            act = parse.parse_act(nn.html(c["eli"]), c["eli"])
        except FileNotFoundError:
            continue
        text = " ".join(p for a in act["articles"] for p in a["paras"])
        if len(text) < 1500:
            continue
        hits = {k_: len(re.findall(rx, text, re.I)) for k_, rx in RIGHTS.items()}
        per_k = 10000 / max(len(text), 1)
        score = sum(min(v * per_k, 3) for v in hits.values())
        score += sum(FLAG_W.get(f, 0) * min(m, 2) for f, m in flags[c["eli"]].items())
        if (c.get("issuer") or "").lower().startswith(("ministar", "ministr")):
            score += 1   # ministers' rulebooks: the narrowest authorisations
        laws = sorted({b.get("law_slug") for b in c.get("basis", []) if b.get("law_slug") in live})
        rows.append({"eli": c["eli"], "title": c["title"], "issuer": c.get("issuer"), "published": c["published"],
                     "laws": laws, "score": round(score, 2), "hits": hits, "flags": dict(flags[c["eli"]]),
                     "chars": len(text), "basis": c.get("basis", []), "basis_raw": c.get("basis_raw")})
    rows.sort(key=lambda r: -r["score"])
    per_law = Counter()
    pick = []
    for r in rows:
        lk = r["laws"][0] if r["laws"] else "?"
        if per_law[lk] >= k or not r["laws"]:
            continue
        per_law[lk] += 1
        r["stratum"] = "risk"
        pick.append(r)
        if len(pick) >= n:
            break
    # random stratum: an unbiased sample of the remaining in-force base bylaws, for the base rate
    import random
    rest = [r for r in rows if r not in pick and r["laws"]]
    for r in random.Random(20261204).sample(rest, min(rnd, len(rest))):
        r["stratum"] = "random"
        pick.append(r)
    (HERE / "scale_bylaws.json").write_text(json.dumps(pick, ensure_ascii=False, indent=1), encoding="utf-8")
    batches = [[r["eli"] for r in pick[i:i + 5]] for i in range(0, len(pick), 5)]
    (HERE / "scale_batches.json").write_text(json.dumps(batches, ensure_ascii=False, indent=1), encoding="utf-8")
    (HERE / "scale_population.json").write_text(json.dumps({"scored": len(rows), "with_law": sum(1 for r in rows if r["laws"]),
        "risk": n, "random": rnd}, indent=1), encoding="utf-8")
    print(len(rows), "scored;", len(pick), "picked in", len(batches), "batches;", len(per_law), "laws")
    for r in pick[:15]:
        print(f"  {r['score']:6.1f} {r['eli']:14} {r['title'][:80]}")


if __name__ == "__main__":
    a = [int(x) for x in sys.argv[1:4]]
    main(*(a + [100, 3, 0][len(a):]))
