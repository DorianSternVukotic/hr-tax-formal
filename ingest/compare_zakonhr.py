"""Compare our consolidated text with zakon.hr's unofficial consolidation.

Used only as an independent check; zakon.hr text is not stored in the corpus.
Usage: python -I -X utf8 ingest/compare_zakonhr.py <zakonhr.html> <our-version.json> <out.json>
"""
from __future__ import annotations

import difflib
import html as htmllib
import json
import re
import sys


def norm(s: str) -> str:
    s = htmllib.unescape(s).replace("\xa0", " ")
    s = s.replace("–", "-").replace("—", "-").replace("„", "»").replace("“", "«")
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"\s+([,.;:%)])", r"\1", s)
    s = re.sub(r"\(\s+", "(", s)
    return s.strip()


def zakonhr_articles(h: str) -> dict[str, str]:
    blocks = re.split(r'<div class="cms-block" id="', h)
    out = {}
    for b in blocks[1:]:
        m = re.search(r'class="cms-zakon-clanak">\s*Članak\s+(\d+\.?\s?[a-z]?)\s*\.?\s*</p>', b)
        if not m:
            continue
        num = m.group(1).replace(".", "").replace(" ", "").lower()
        if num in out:  # later blocks are amending acts' own provisions
            continue
        content = b.split('<div class="cms-block-content">', 1)
        if len(content) < 2:
            continue
        body = content[1]
        body = re.sub(r"<(p|tr|br|li|div)\b[^>]*>", "\n", body, flags=re.I)
        body = re.sub(r"<[^>]+>", " ", body)
        body = re.split(r'class="cms-block-(?:related|links|propisi)', body)[0]
        out[num] = re.sub(r"\s\d+\.\s(Pravilnik|Uredba|Odluka|Naputak)\b.*$", "", norm(body))
    return out


def ours(v: dict) -> dict[str, str]:
    out = {}
    for a in v["articles"]:
        txt = " ".join(p.replace("[TABLE]\n", " ").replace("|", " ").replace("\n", " ") for p in a["paras"])
        out[a["num"]] = norm(txt)
    return out


def main(zh: str, ov: str, outp: str) -> None:
    z = zakonhr_articles(open(zh, encoding="utf-8", errors="replace").read())
    o = ours(json.load(open(ov, encoding="utf-8")))
    rows = []
    for num in sorted(set(z) | set(o), key=lambda x: (int(re.match(r"\d+", x).group()), x)):
        a, b = o.get(num), z.get(num)
        if a is None or b is None:
            rows.append({"art": num, "ratio": 0.0, "ours": (a or "")[:300], "zakonhr": (b or "")[:300],
                         "note": "missing in " + ("ours" if a is None else "zakon.hr")})
            continue
        if re.sub(r"\W", "", a) == re.sub(r"\W", "", b):
            continue
        sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
        diffs = []
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag != "equal":
                diffs.append({"ours": a[max(0, i1 - 40):i2 + 40], "zakonhr": b[max(0, j1 - 40):j2 + 40]})
        rows.append({"art": num, "ratio": round(sm.ratio(), 4), "diffs": diffs[:8]})
    json.dump(rows, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    same = len(set(z) & set(o)) - len([r for r in rows if r.get("diffs")])
    print(json.dumps({"articles_ours": len(o), "articles_zakonhr": len(z), "identical_modulo_punct": same,
                      "differing": len([r for r in rows if r.get("diffs")]),
                      "missing": len([r for r in rows if r.get("note")])}))


if __name__ == "__main__":
    main(*sys.argv[1:4])
