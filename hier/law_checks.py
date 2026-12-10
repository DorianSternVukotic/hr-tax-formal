"""Run the hier/ text detectors over every law in force.

Output: hier/out/law_candidates.json
Usage:  python -I -X utf8 hier/law_checks.py
"""
from __future__ import annotations

import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402
import detectors as D

import nn  # noqa: E402  (path set by common)
import parse  # noqa: E402


def main() -> None:
    t0 = time.time()
    laws = C.load_laws()
    live = C.in_force_laws()
    live_slugs = {l["slug"] for l in live}
    titles_live = [D.stems(l["title"]) for l in live]
    titles_gone = [(D.stems(l["title"]), l["title"]) for l in laws if l["slug"] not in live_slugs]
    out = []
    freq: dict = {}
    for l in live:
        act = C.law_text(l["slug"])
        for a in (act or {}).get("articles", []):
            for p in a.get("paras", []):
                for w in D.TOK.findall(p.lower()):
                    if w.isalpha():
                        freq[w] = freq.get(w, 0) + 1
    for n, l in enumerate(live, 1):
        act = C.law_text(l["slug"])
        if not act:
            continue
        base = {"slug": l["slug"], "title": l["title"], "version": act["version"]}
        for det in (D.ref_content(act), D.near_dup(act), D.one_word(act, freq), D.descr_ref(act, titles_live, titles_gone)):
            for c in det:
                out.append({**base, **c})
        for s in C.sources(l["slug"]):
            if s.get("role") == "pročišćeni tekst" or not s.get("published") or "pročišćeni" in (s.get("title") or "").lower():
                continue
            try:
                a = parse.parse_act(nn.html(s["eli"]), s["eli"])
            except Exception as e:  # cache miss or parse failure: note and go on
                print("skip", s["eli"], e, file=sys.stderr)
                continue
            for c in D.dated_force(a, s["published"]):
                out.append({**base, "act": s["eli"], "act_title": s.get("title"), **c})
        if n % 100 == 0:
            print(f"{n}/{len(live)} laws, {len(out)} candidates, {time.time() - t0:.0f}s", flush=True)
    C.write("law_candidates.json", out)
    print(Counter((c["detector"], c["tier"]) for c in out))


if __name__ == "__main__":
    main()
