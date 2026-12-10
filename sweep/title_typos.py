"""Spelling slips in the titles of laws as published in NN.

  python -I -X utf8 sweep/title_typos.py

A word of a law's title (Zakon …, including amending acts) is a candidate when
* it occurs at most twice in all NN titles and at most twice in the text of
  the whole corpus (every law in force, latest version, plus every title), and
* one edit away there is a word that occurs at least 20 times, and
* the pair is not just two inflections of one word (same stem, different
  ending), unless the candidate itself is not a word of the corpus at all.

Writes sweep/out/title_typos.json.  Every candidate is then read by hand: the
printed heading of the act (not the search index) decides.
"""
from __future__ import annotations

import collections
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sweep"))
from catalog import clean, lev  # noqa: E402

WORD = re.compile(r"[A-Za-zČĆŽŠĐčćžšđ]+")
ENDINGS = ("a", "e", "i", "o", "u", "om", "oj", "im", "ih", "og", "oga", "ome", "omu", "ama", "ima", "ju", "em")


def main() -> None:
    rows = [json.loads(l) for l in (ROOT / "data" / "nn_index.jsonl").read_text(encoding="utf-8").splitlines()]
    tw = collections.Counter()
    for r in rows:
        tw.update(w.lower() for w in WORD.findall(clean(r["title"])))
    cw = collections.Counter()
    for d in (ROOT / "sweep" / "corpus").iterdir():
        vs = sorted((d / "versions").glob("*.json"))
        if not vs:
            continue
        v = json.loads(vs[-1].read_text(encoding="utf-8"))
        for a in v["articles"]:
            for p in a["paras"]:
                cw.update(w.lower() for w in WORD.findall(p))
    allw = tw + cw
    common = [w for w, c in allw.items() if c >= 20 and len(w) >= 4]
    by_len: dict = collections.defaultdict(list)
    for w in common:
        by_len[len(w)].append(w)
    laws = [r for r in rows if re.match(r"^(?:Zakon\w*|Ustavni\s+zakon|Kazneni\s+zakon|Opći\s+porezni|Obiteljski\s+zakon|Pomorski\s+zakonik)", clean(r["title"]))]
    out = []
    for r in laws:
        t = clean(r["title"])
        if len(t) >= 195:
            tail = WORD.findall(t)[-1].lower()  # the search index cuts long titles at ~200 characters
        else:
            tail = None
        for w in dict.fromkeys(x.lower() for x in WORD.findall(t)):
            if len(w) < 4 or w == tail or tw[w] > 2 or cw[w] > 2:
                continue
            near = [f for n in (len(w) - 1, len(w), len(w) + 1) for f in by_len.get(n, []) if f != w and lev(w, f, 1) <= 1]
            if not near:
                continue
            f = max(near, key=lambda x: allw[x])
            # two inflections of one word: same stem, endings from the usual set
            stem = min(len(w), len(f))
            while stem and w[:stem] != f[:stem]:
                stem -= 1
            inflection = w[stem:] in ENDINGS + ("",) and f[stem:] in ENDINGS + ("",) and cw[w] > 0
            if inflection:
                continue
            out.append({"eli": r["eli"], "title": t, "word": w, "likely": f, "freq_word": allw[w],
                        "freq_likely": allw[f]})
    (ROOT / "sweep" / "out" / "title_typos.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(out), "candidates")
    for o in out:
        print(f"{o['eli']:16} {o['word']:>16} -> {o['likely']:<16} {o['title'][:110]}")


if __name__ == "__main__":
    main()
