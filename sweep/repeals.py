"""Find which laws in the catalogue have been repealed by another act, from
(1) repeal clauses in the text of every law ('Danom stupanja na snagu ovoga
Zakona prestaje važiti Zakon o X (»Narodne novine«, br. …)'), and
(2) ELI metadata of the law itself (eli:repealed_by, date_no_longer_in_force).

  python -I -X utf8 sweep/repeals.py [--fetch]

Without --fetch only texts already in the cache are read; with --fetch the
base text of every catalogued law is downloaded (rate-limited).  Writes
sweep/repeals.json, which sweep/catalog.py applies to laws.json.

A clause repeals a law when the citation that follows (or precedes) the verb
names the issue of the law's original publication or of a pročišćeni tekst,
and the law's name stands before that citation.  A clause that names only
some provisions ('prestaju važiti odredbe članaka 5. do 9. Zakona o X') is a
partial repeal and does not take the law out of force; 'osim članka …' after
the citation is recorded as repealed with exceptions.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ingest"))
sys.path.insert(0, str(ROOT / "sweep"))
import nn  # noqa: E402
import parse  # noqa: E402
from build_all import law_rx  # noqa: E402
from catalog import lev  # noqa: E402

LAWS_P = ROOT / "sweep" / "laws.json"
OUT = ROOT / "sweep" / "repeals.json"
TODAY = "2026-12-03"
VERB = re.compile(r"prestaj\w*\s+(?:s\s+)?važiti|prestaj\w*\s+(?:s\s+)?važenjem|stavlja(?:ju)?\s+se\s+izvan\s+snage", re.I)
CIT = re.compile(r"\(\s*»?\s*Narodne\s+novine\s*«?,?\s*(?:br\.|broj)\s*([^)]*)\)", re.I)
SENT_SPLIT = re.compile(r"(?<=[)a-zčćžšđ«]\.)\s+(?=[A-ZČĆŽŠĐ»])")
PARTIAL_MID = re.compile(r"\b(?:odredb\w*|član(?:ak|ka|ku|ci|aka|cima|ke)\b|stav(?:ak|ka|ku|ci|aka|cima|ke)\b|točk\w*|glav[aei]\b|dio\b|dijel\w*|poglavlj\w*|prilog\w*)", re.I)
PARTIAL = re.compile(r"\b(?:odredb\w*|član\w*|glav\w*|dio\b|dijel\w*|poglavlj\w*|točk\w*|stav\w*|podstav\w*|prilog\w*)", re.I)
MONTHS = {m: i + 1 for i, m in enumerate(["siječnja", "veljače", "ožujka", "travnja", "svibnja", "lipnja", "srpnja",
                                          "kolovoza", "rujna", "listopada", "studenoga", "prosinca"])}
MONTHS["studenog"] = 11


def cached(url: str, suffix: str) -> bool:
    return nn._cache_path(url, suffix).exists()


def html_if(eli: str, fetch: bool) -> str | None:
    if fetch or cached(nn.eli_url(eli) + "/hrv/html", ".html"):
        try:
            return nn.html(eli)
        except Exception:
            return None
    return None


def md_if(eli: str, fetch: bool) -> dict | None:
    if fetch or cached(nn.eli_url(eli) + "/json-ld", ".jsonld"):
        try:
            return nn.metadata(eli)
        except Exception:
            return None
    return None


def nums(s: str) -> list[tuple[int, int]]:
    out = []
    for a, b in re.findall(r"(\d{1,3})\s*/\s*(\d{2,4})", s):
        y = int(b)
        y = y if y > 100 else (2000 + y if y < 50 else 1900 + y)
        out.append((int(a), y))
    return out


def paragraphs(h: str) -> list[str]:
    return [t for k, t in parse.blocks(h) if k != "table"]


def clause_units(paras: list[str]):
    """Sentences containing a repeal verb, each extended by the list items that
    follow when it ends with a colon."""
    for i, p in enumerate(paras):
        if not VERB.search(p):
            continue
        for s in SENT_SPLIT.split(p):
            if not VERB.search(s):
                continue
            unit = s
            if s.rstrip().endswith(":"):
                j = i + 1
                while j < len(paras) and re.match(r"^\s*(?:[–-]|\d{1,2}\.|[a-zčćžšđ]\))\s", paras[j]):
                    unit += "\n" + paras[j]
                    j += 1
            yield unit


def taken_over(key: str, named: str) -> bool:
    """A 1991 'Zakon o preuzimanju Zakona o X' is spent when a later law repeals
    'Zakon o X' cited by the takeover act's own issue."""
    m = re.match(r"o preuzimanju zakona (o .+)$", key)
    named = re.sub(r"\s+", " ", named.lower()).strip()
    return bool(m and len(named) >= 12 and m.group(1).startswith(named))


def date_in(s: str) -> str | None:
    m = re.search(r"(\d{1,2})\.\s*(" + "|".join(MONTHS) + r")\s+(\d{4})", s)
    if m:
        return f"{m.group(3)}-{MONTHS[m.group(2)]:02d}-{int(m.group(1)):02d}"
    return None


def scan(eli: str, h: str, by_issue: dict, laws: dict) -> list[dict]:
    out = []
    y_e = tuple(int(x) for x in eli.split("/"))
    for unit in clause_units(paragraphs(h)):
        vm = VERB.search(unit)
        for cm in CIT.finditer(unit):
            cands = []
            for c in nums(cm.group(1)):
                for slug, role in by_issue.get(c, []):
                    l = laws[slug]
                    if tuple(int(x) for x in l["base"].split("/")) >= y_e:
                        continue
                    cands.append((slug, role))
            if not cands:
                continue
            pre = unit[max(0, cm.start() - 260):cm.start()]
            for slug, role in dict.fromkeys(cands):
                l = laws[slug]
                names = list(law_rx(l).finditer(pre))
                if names:
                    nm = names[-1]
                else:
                    # a law renamed after its base was published ('spomendanu' -> 'spomendanima'):
                    # the name right before the citation of its base issue is within a few edits
                    nm = re.search(r"\b(?:Zakon|Zakona|Zakonu)\s+(o\s+[^()»«]{8,200}?)\s*$", pre)
                    if not (role == "base" and nm and l.get("key")
                            and (lev(nm.group(1).lower(), l["key"], 3) <= 3 or taken_over(l["key"], nm.group(1)))):
                        continue
                name_at = cm.start() - len(pre) + nm.start()
                if re.search(r"na\s+snagu\s*$", unit[max(0, name_at - 30):name_at], re.I):
                    # 'Stupanjem na snagu Zakona o X (…) prestaje važiti Zakon o Y': X is a time condition
                    continue
                # clause text that governs this name: verb .. name (verb first) or start .. name (subject first)
                gov = unit[vm.end():name_at] if vm.start() < name_at else unit[:name_at]
                # only the last coordinated item matters: '…, Zakon o A (…), odredbe članka 5. Zakona o B (…)'
                gov = re.split(r"\)\s*[,;]|\n", gov)[-1]
                # '… članci 48. – 80. Pomorskog zakonika (…) i Zakon o morskim lukama (…)': a law named in
                # the nominative after ') i' is a coordinated subject of its own, not governed by 'članci'
                if re.match(r"Zakon\s", unit[name_at:]) and re.search(r"\)\s*i\s*$", gov):
                    gov = ""
                after = unit[cm.end():cm.end() + 160]
                # subject first: 'u Zakonu o X (…) odredbe članka 3. … prestaju važiti'
                mid = unit[cm.end():vm.start()] if vm.start() >= cm.end() else ""
                mid = re.split(r"\(|\b(?:Zakon|Uredb|Pravilnik|Odluk)", mid)[0]
                partial = bool(PARTIAL_MID.search(mid)) or bool(PARTIAL.search(gov)) or bool(re.match(r"\s*,?\s*(?:u\s+dijelu|glede|u\s+odnosu\s+na)\b", after, re.I))
                exc = bool(re.match(r"\s*,?\s*(?:osim|izuzev|s\s+iznimkom)\b", after, re.I))
                d = date_in(unit)
                out.append({"law": slug, "law_base": l["base"], "role": role, "by": eli, "kind": "partial" if partial else
                            ("repealed_except" if exc else "repealed"), "date_in_clause": d,
                            "pending": bool(d and d > TODAY), "clause": unit[:700]})
    return out


def main(fetch: bool) -> None:
    laws = {l["slug"]: l for l in json.loads(LAWS_P.read_text(encoding="utf-8"))["laws"]}
    by_issue: dict = {}
    for l in laws.values():
        for role, es in (("base", [l["base"]]), ("pt", l["pt"])):
            for e in es:
                y, i, _ = e.split("/")
                by_issue.setdefault((int(i), int(y)), []).append((l["slug"], role))
    scan_list = []
    for l in laws.values():
        scan_list += [l["base"]] + l["pt"] + l["amendments"]
    scan_list = sorted(set(scan_list), key=lambda e: tuple(int(x) for x in e.split("/")))
    found, eli_meta, seen = [], [], 0
    bases = {l["base"] for l in laws.values()} | {e for l in laws.values() for e in l["pt"]}
    for k, e in enumerate(scan_list):
        h = html_if(e, fetch and e in bases)
        if h is None:
            continue
        seen += 1
        found += scan(e, h, by_issue, laws)
        if k % 200 == 0:
            print(f"{k}/{len(scan_list)} scanned {seen}, repeal clauses {len(found)}", flush=True)
    for l in laws.values():
        for e in [l["base"]] + l["pt"][-1:]:
            md = md_if(e, fetch and int(e.split("/")[0]) >= 2015)
            if not md:
                continue
            rb = md.get("rel", {}).get("repealed_by", [])
            dn = md.get("date_no_longer_in_force")
            if rb or dn:
                eli_meta.append({"law": l["slug"], "eli": e, "repealed_by": rb, "date_no_longer_in_force": dn})
    OUT.write_text(json.dumps({"scanned": seen, "clauses": found, "eli": eli_meta}, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    full = {r["law"] for r in found if r["kind"] != "partial" and not r["pending"]}
    print(f"scanned {seen} acts; {len(found)} repeal mentions; {len(full)} laws repealed by text; "
          f"{len(eli_meta)} with ELI repeal metadata")


if __name__ == "__main__":
    if "--interval" in sys.argv:
        nn._MIN_INTERVAL = float(sys.argv[sys.argv.index("--interval") + 1])
    if "--out" in sys.argv:
        OUT = Path(sys.argv[sys.argv.index("--out") + 1])
    main("--fetch" in sys.argv[1:])
