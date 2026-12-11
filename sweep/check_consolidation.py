"""Regression check for known consolidation errors (task fix-consolidation).

  NN_OFFLINE=1 python -I -X utf8 sweep/check_consolidation.py

Reads the built corpus (sweep/corpus/<slug>/versions, log.json) and the NN cache. Each expected wording is
first checked verbatim in the cached NN act it comes from, then in our consolidated article as of the date.
Exit status 1 if any check fails. Rebuild a law with: sweep/build_all.py build --only <slug>.
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ingest"))
import nn  # noqa: E402

CORPUS = ROOT / "sweep" / "corpus"
TODAY = "2026-12-11"
ZKP, ZOR = "kaznenom-postupku-2008", "radu-2014"
OSRH, FVG = "sluzbi-u-oruzanim-snagama-republike-hrvatske-2013", "financiranju-vodnoga-gospodarstva-2009"

# (slug, date, article, kind, fragment, NN act the fragment is quoted from)
#   has: the article contains the fragment; lacks: it does not; absent: no such article; deleted: 'Brisan.'
CASES = [
    # ZKP čl. 139 st. 5 as amended by NN 80/22 čl. 15 (unparsed op 'briše se točka, stavlja zarez i dodaju riječi')
    (ZKP, TODAY, "139", "has", "koji se može osigurati i putem zatvorenog tehničkog uređaja za vezu na daljinu", "2022/80/1169"),
    (ZKP, TODAY, "139", "has", "s braniteljem, koji se može", ""),  # the join: dot dropped, comma added
    # ZKP čl. 142 rewritten by NN 70/17 čl. 47 (instruction printed in the article-number style)
    (ZKP, TODAY, "142", "has", "razgovarati s njima te im pomoći u izboru branitelja", "2017/70/1661"),
    (ZKP, TODAY, "142", "lacks", "u skladu s međunarodnim pravom", "2011/121/2386"),
    # ZKP čl. 409.a (NN 80/22 čl. 32): in force 1.10.2024, postponed to 1.5.2025 (NN 36/24 čl. 29), then to
    # 1.7.2027 (NN 72/25 čl. 20)
    (ZKP, TODAY, "409a", "absent", "", ""),
    (ZKP, "2027-07-01", "409a", "has", "Rasprava se snima.", "2022/80/1169"),
    (ZKP, TODAY, "409", "has", "O postupanju na raspravi se vodi zapisnik", "2011/121/2386"),
    # Zakon o radu: glava IV.a, čl. 221.a-221.p (NN 151/22 čl. 56, in force 1.1.2024 by its čl. 67)
    (ZOR, "2023-12-31", "221a", "absent", "", ""),
    (ZOR, "2024-01-01", "221a", "has", "Ovom se glavom Zakona uređuje rad koji se obavlja korištenjem digitalnih radnih platformi", "2022/151/2343"),
    (ZOR, "2024-01-01", "221p", "has", "Evidencija o radu korištenjem digitalnih radnih platformi", "2022/151/2343"),
    (ZOR, TODAY, "18a", "has", "Radnik koji je zaposlen i radi u punom radnom vremenu kod jednog poslodavca", "2022/151/2343"),
    (ZOR, TODAY, "88", "has", "ne primjenjuju se odredbe ovoga Zakona o radnom vremenu, stanci te o dnevnom i tjednom odmoru", "2022/151/2343"),
    # Zakon o službi u OSRH: NN 125/19 čl. 58-59 amend the NN 30/18 act (its čl. 87, 88), not the law
    (OSRH, TODAY, "87", "has", "Vojne osobe obvezne su steći, održavati i usavršavati odgovarajuću razinu znanja stranog jezika", "2013/73/1453"),
    (OSRH, TODAY, "88", "has", "Odabrani kandidati potpisuju s Ministarstvom obrane ugovor", "2013/73/1453"),
    # Zakon o financiranju vodnoga gospodarstva: NN 36/24 čl. 2 'Naslov iznad članka 6. te članci 6. do 12. brišu se'
    (FVG, "2024-06-30", "6", "lacks", "Brisan.", ""),
    # anchor of 'iza riječi: »odgovor« briše se točka …' is the word before the dot, not 'odgovoriti' (NN 151/22)
    ("administrativnoj-suradnji-u-podrucju-poreza-2016", TODAY, "17", "has",
     "koji ne smije biti dulji od šest mjeseci od datuma primitka zahtjeva", "2022/151/2338"),
    ("administrativnoj-suradnji-u-podrucju-poreza-2016", TODAY, "17", "has", "nije u mogućnosti odgovoriti na zahtjev", ""),
] + [(FVG, "2024-07-01", str(n), "deleted", "", "") for n in range(6, 13)]

# failed + unparsed instructions per law must not grow back (values after the fix, 2026-12-11)
SHAKY_MAX = {ZKP: 98, ZOR: 1, OSRH: 26, FVG: 15}

AMENDING_REF = re.compile(r"^U\s+(?:Zakonu|Uredbi)\s+o\s+(?:izmjeni|izmjenama|dopuni|dopunama)\s")


def flat(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


_acts: dict[str, str] = {}


def nn_text(eli: str) -> str:
    if eli not in _acts:
        raw = nn.html(eli)
        raw = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else raw
        _acts[eli] = flat(html.unescape(re.sub(r"<[^>]+>", " ", raw)))
    return _acts[eli]


def article(slug: str, date: str, num: str) -> dict | None:
    vs = sorted(v for v in (CORPUS / slug / "versions").glob("*.json") if v.stem <= date)
    if not vs:
        return None
    v = json.loads(vs[-1].read_text(encoding="utf-8"))
    return next((a for a in v["articles"] if a["num"] == num), None)


def main() -> int:
    bad = 0
    for slug, date, num, kind, frag, src in CASES:
        label = f"{slug} čl. {num} @ {date} {kind} {frag[:50]!r}"
        if frag and src and flat(frag) not in nn_text(src):
            print(f"QUOTE NOT IN NN {src}: {label}")
            bad += 1
            continue
        a = article(slug, date, num)
        body = flat(" ".join(a["paras"])) if a else ""
        ok = {"has": a is not None and flat(frag) in body,
              "lacks": a is not None and flat(frag) not in body,
              "absent": a is None,
              "deleted": a is not None and body == "Brisan."}[kind]
        print(("ok   " if ok else "FAIL ") + label)
        bad += not ok
    for slug, mx in SHAKY_MAX.items():
        log = json.loads((CORPUS / slug / "log.json").read_text(encoding="utf-8"))
        n = sum(r["status"] in ("failed", "unparsed") for r in log)
        ok = n <= mx
        print(("ok   " if ok else "FAIL ") + f"{slug} shaky {n} <= {mx}")
        bad += not ok
    # no instruction that names an amending act may change the law's own text
    wrong = []
    for d in sorted(CORPUS.iterdir()):
        f = d / "log.json"
        if f.exists():
            wrong += [(d.name, r["amend"], r["amend_art"]) for r in json.loads(f.read_text(encoding="utf-8"))
                      if AMENDING_REF.match(r["text"]) and r["status"] in ("applied", "widened", "repaired")]
    print(("ok   " if not wrong else "FAIL ") + f"instructions amending an amending act applied to a law: {len(wrong)}")
    for w in wrong[:20]:
        print("       ", *w)
    bad += bool(wrong)
    print(f"{'FAILED' if bad else 'PASSED'}: {bad} failing checks")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
