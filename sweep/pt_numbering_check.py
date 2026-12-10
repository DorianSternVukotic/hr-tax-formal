"""Laws whose catalogue base is a pročišćeni tekst, and whose later amendments cite the
law without that tekst (so they may follow the original numbering, not the tekst's).

  python -I -X utf8 sweep/pt_numbering_check.py
"""
import json, sys, re
from pathlib import Path
ROOT = str(Path(__file__).resolve().parents[1])
sys.path[:0] = [ROOT + "/ingest", ROOT + "/sweep", ROOT + "/audit"]
import os; os.chdir(ROOT)
import nn, parse
laws = json.load(open("sweep/laws.json", encoding="utf-8"))["laws"]
F = json.load(open("sweep/findings.json", encoding="utf-8"))
by = {}
for f in F: by.setdefault(f["act"], []).append(f)
def blocks(e):
    if not nn._cache_path(nn.eli_url(e) + "/hrv/html", ".html").exists(): return None
    try: return [t for k, t in parse.blocks(nn.html(e)) if k != "table"]
    except Exception: return None
CIT = re.compile(r"Narodne\s+novine\W{0,3},?\s*(?:br\.|broj)\s*([^)]*?)(?:\)|,?\s+u\s+član|$)", re.I)
risky, n_pt = [], 0
for l in laws:
    b = blocks(l["base"])
    if not b or not any(re.search(r"pročišćeni\s+tekst", t, re.I) for t in b[:8]): continue
    n_pt += 1
    y, i, _ = l["base"].split("/"); pt = f"{int(i)}/{y[2:]}"
    cites, miss = 0, []
    for e in l["amendments"]:
        ab = blocks(e)
        if not ab: continue
        for t in ab[:30]:
            if not re.search(r"^U\s+Zakonu|Zakon\w*\s+o", t): continue
            m = CIT.search(t)
            if m:
                cites += 1
                iss = re.sub(r"[\s.]", "", m.group(1))
                if not re.search(rf"(?<!\d){int(i)}/{y[2:]}\b|(?<!\d){int(i)}/{y}\b", iss): miss.append(e)
                break
    if miss: risky.append((l["slug"], l["base"], pt, cites, len(miss), [(f["id"], f["live"]) for f in by.get(l["slug"], [])]))
print("laws based on a pročišćeni tekst:", n_pt, "| with amendments citing the law without the PT issue:", len(risky))
for r in risky: print(" ", r)
