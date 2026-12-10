"""Extract every citation of an EU act from the laws in force (current text)
and map it to a CELEX number.

Output: hier/out/eu_refs.json  [{slug, law, art, stavak, kind, celex, cited, title_cited, oj, transposition, text}]
Usage:  python -I -X utf8 hier/eu_refs.py
"""
from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

BODY = r"(?:\s+(?:Vijeća|Komisije|Europskog\s+parlamenta\s+i\s+Vijeća|Europske\s+središnje\s+banke|Europskog\s+parlamenta))?"
EU_RX = re.compile(
    r"\b(?P<type>(?:provedben\w+\s+|delegiran\w+\s+|okvirn\w+\s+)?(?:direktiv|uredb|odluk|preporuk)\w*)"
    + BODY +
    r"\s*(?:\((?P<br>EU|EZ|EEZ|Euratom|ZVSP|PUP|EZUČ|EU,\s*Euratom)\))?" + BODY +
    r"\s*(?P<nr>br\.|broj)?\s*(?P<a>\d{1,4})/(?P<b>\d{1,4})(?:/(?P<suf>EU|EZ|EEZ|Euratom|ZVSP|PUP|EZUČ|UNSD))?"
    r"(?P<rest>[^;]{0,400})", re.I)
OJ_RX = re.compile(r"\(\s*SL\s+(?P<ser>L|C)\s+(?P<no>\d+[A-Z]?)\s*,\s*(?P<d>\d{1,2})\.\s*(?P<m>\d{1,2})\.\s*(?P<y>\d{4})\.?", re.I)
TRANSPOSE = re.compile(r"(?:ovim\s+se\s+zakonom|ovaj\s+zakon)\s+[^.]{0,80}?(?:prenos\w*|preuzim\w*|osigurava\s+provedb\w*|"
                       r"usklađuj\w*|uređuje\s+provedb\w*|provodi)", re.I)


def year_ok(s: str) -> bool:
    return len(s) == 4 and 1951 <= int(s) <= 2026 or len(s) == 2


def full_year(s: str) -> int:
    n = int(s)
    if len(s) == 2:
        return 1900 + n if n >= 51 else 2000 + n
    return n


def to_celex(m: re.Match) -> tuple[str, str] | None:
    t = m.group("type").lower()
    letter = ("F" if "okvirn" in t else "L" if "direktiv" in t else "R" if "uredb" in t
              else "D" if "odluk" in t else "H")
    a, b = m.group("a"), m.group("b")
    br = m.group("br") or ""
    suf = m.group("suf") or ""
    if not (br or suf):
        return None
    ya, yb = year_ok(a), year_ok(b)
    if len(a) == 4 and ya and int(a) >= 2015 and "EU" in br:
        year, no = a, b   # numbering since 2015: Uredba (EU) 2016/679, also written "br. 2016/679"
    elif letter == "R" and not suf and (m.group("nr") or (yb and not ya)):
        year, no = b, a   # Uredba (EZ) br. 1907/2006
    elif ya:
        year, no = a, b   # Direktiva 2006/112/EZ, Uredba (EU) 2016/679
    elif yb:
        year, no = b, a
    else:
        return None
    y = full_year(year)
    if not 1951 <= y <= 2026:
        return None
    return f"3{y}{letter}{int(no):04d}", letter


def cited_date(rest: str) -> str | None:
    m = re.match(r"\s*(?:Europskog\s+parlamenta\s+i\s+Vijeća|Vijeća|Komisije|Europske\s+središnje\s+banke)?\s*"
                 r"[оo]d\s+(\d{1,2}\.\s*[a-zčćđšž]+\s+\d{4})", rest, re.I)
    return C.parse_date(m.group(1)) if m else None


def cited_title(rest: str) -> str:
    m = re.match(r"\s*(?:Europskog\s+parlamenta\s+i\s+Vijeća|Vijeća|Komisije|Europske\s+središnje\s+banke)?\s*"
                 r"[оo]d\s+\d{1,2}\.\s*[a-zčćđšž]+\s+\d{4}\.?\s*o\s+(.{5,300}?)"
                 r"(?:\s*\(\s*(?:SL|OJ)\b|\s*\(Tekst\s+značajan|;|\s+\(u\s+daljnjem|\s+\(\s*»|$)", rest, re.I)
    return m.group(1).strip(" ,.") if m else ""


def main() -> None:
    out = []
    for law in C.in_force_laws():
        act = C.law_text(law["slug"])
        if not act:
            continue
        for a in act.get("articles", []):
            for st, tk, p in C.labelled(a.get("paras", [])):
                tr = bool(TRANSPOSE.search(p)) or "usklađivanje s propisima europske unije" in (a.get("heading") or "").lower()
                for m in EU_RX.finditer(p):
                    c = to_celex(m)
                    if not c:
                        continue
                    oj = OJ_RX.search(m.group("rest")[:250])
                    out.append({"slug": law["slug"], "law": law["title"], "art": a["num"], "stavak": st,
                                "kind": c[1], "celex": c[0], "cited": m.group(0)[:len(m.group(0)) - len(m.group("rest"))],
                                "title_cited": cited_title(m.group("rest")),
                                "date_cited": cited_date(m.group("rest")),
                                "oj": ({"ser": oj.group("ser").upper(), "no": oj.group("no"),
                                        "date": f"{oj.group('y')}-{int(oj.group('m')):02d}-{int(oj.group('d')):02d}"}
                                       if oj else None),
                                "transposition": tr, "text": p[:700]})
    C.write("eu_refs.json", out)
    print(len(out), "citations;", len({o["celex"] for o in out}), "distinct CELEX;",
          len({o["slug"] for o in out}), "laws;", Counter(o["kind"] for o in out))


if __name__ == "__main__":
    main()
