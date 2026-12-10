"""Title slips in the NN register (search index / ELI metadata) versus the
act's printed heading, found by sweep/title_typos.py and checked by reading
each heading.  Writes the 'title_slip' entries of sweep/manual_findings.json.

  python -I -X utf8 sweep/manual_titles.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ingest"))
import nn  # noqa: E402
import parse  # noqa: E402

# eli, wrong (as in the register title), right (as printed, any case)
SLIPS = [
    ("2009/36/792", "područjoj", "PODRUČNOJ"),
    ("2009/36/793", "područjoj", "PODRUČNOJ"),
    ("2009/36/795", "dioničih", "DIONIČKIH"),
    ("2012/144/3075", "samooupravi", "SAMOUPRAVI"),
    ("2013/94/2129", "Zakonn", "Zakon o izmjenama i dopuni Zakona o sportu"),
    ("2016/44/1134", "o oboljšanju", "O POBOLJŠANJU"),
    ("1992/91/2364", "đopunama", "dopunama"),
    ("1993/34/609", "tekt", "tekst"),
    ("1995/36/722", "fondacijama", "FUNDACIJAMA"),
    ("1997/142/2020", "ustupunju", "USTUPANJA"),
    ("1998/102/1410", "invallidskog", "INVALIDSKOG"),
    ("2006/141/3190", "osnnovnu", "OSNOVNU"),
]


def register_title(eli: str) -> tuple[str, str]:
    if int(eli.split("/")[0]) >= 2015:
        md = nn.metadata(eli)
        if md and md.get("title"):
            return md["title"], "ELI metadata, eli:title"
    for line in (ROOT / "data" / "nn_index.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if r["eli"] == eli:
            return r["title"], "NN search listing"
    raise KeyError(eli)


def heading(eli: str) -> list[str]:
    bl = parse.blocks(nn.html(eli))
    first_art = next((i for i, (k, _) in enumerate(bl) if k == "art"), len(bl))
    return [re.sub(r"\s+", " ", t).strip() for k, t in bl[:min(first_art, 16)]]


def main() -> None:
    p = ROOT / "sweep" / "manual_findings.json"
    old = [f for f in (json.loads(p.read_text(encoding="utf-8")) if p.exists() else []) if f["kind"] != "TITLE"]
    out = []
    for eli, wrong, right in SLIPS:
        reg, src = register_title(eli)
        hb = heading(eli)
        ok_reg = wrong in reg
        ok_abs = not any(wrong in b or wrong.upper() in b for b in hb)
        ok_right = any(right in b or right.upper() in b for b in hb)
        r_needle = right if any(right in b for b in hb) else right.upper()
        status = "verified" if (ok_reg and ok_abs and ok_right) else f"CHECK reg={ok_reg} absent={ok_abs} right={ok_right}"
        print(f"{eli:15} {wrong:14} {status}")
        if status != "verified":
            continue
        out.append({
            "id": "S-T" + eli.replace("/", "-"), "cid": None, "kind": "TITLE", "act": eli, "law": reg,
            "review_category": "TITLE register slip", "fault_type": "metadata", "severity": "clerical",
            "live": True, "period": "register entry as of " + "2026-12-03", "where": f"NN {eli}: register title",
            "summary": f"The NN register title ({src}) reads »{wrong}« where the act's printed heading has »{r_needle}«; "
                       "searching the register for the correct word misses this act.",
            "sources": [eli], "evidence": {"citing_eli": eli, "citing_quote": None, "register_title": reg},
            "quote_ok": {}, "cert": {"type": "title_slip", "eli": eli, "register": src, "register_title": reg,
                                     "title_blocks": hb, "wrong": wrong, "right": r_needle,
                                     "wrong_upper": wrong.upper() if wrong.upper() != wrong else None}})
    p.write_text(json.dumps(old + out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(out), "title slips written")


if __name__ == "__main__":
    main()
