"""Scan cached Constitutional Court (USRH) decisions in data/nn_index.jsonl for
mentions of the laws under cross-check.  Offline only: never fetches."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ingest"))
import nn  # noqa: E402

LAWS = {
    "reviziji": r"Zakona? o reviziji\b",
    "ZEK": r"Zakona? o elektroničkim komunikacijama",
    "ZGO": r"Zakona? o gospodarenju otpadom",
    "lovstvo": r"Zakona? o lovstvu",
    "ZTK": r"Zakona? o tržištu kapitala",
    "ZPU": r"Zakona? o Poreznoj upravi",
    "vode": r"Zakona? o vodama",
    "zarazne": r"Zakona? o zaštiti pučanstva od zaraznih bolesti",
    "ZPD": r"Zakona? o porezu na dohodak",
}
rows = [json.loads(l) for l in (ROOT / "data" / "nn_index.jsonl").open(encoding="utf-8")]
cand = [r for r in rows if re.search(r"Ustavnog suda", r["title"]) and re.search(r"U-I-|U-II-|U-X-", r["title"])
        and int(r["eli"].split("/")[0]) >= 2007]
cached = missing = 0
for r in cand:
    p = nn._cache_path(nn.eli_url(r["eli"]) + "/hrv/html", ".html")
    if not p.exists():
        missing += 1
        continue
    cached += 1
    t = re.sub(r"<[^>]+>", " ", p.read_text(encoding="utf-8", errors="replace"))
    t = re.sub(r"\s+", " ", t)
    hits = [k for k, pat in LAWS.items() if re.search(pat, t)]
    if hits:
        # pull the operative sentence(s)
        ops = re.findall(r"(?:ukida|ukidaju|ne prihvaća|odbacuje|pokreće)[^.]{0,300}\.", t)
        print(r["eli"], r["title"][:90], hits)
        for o in ops[:4]:
            if any(re.search(LAWS[h], o) for h in hits):
                print("    >", o[:300])
print(f"USRH U-I/U-II/U-X decisions in index: {len(cand)}, cached: {cached}, not cached: {missing}")
