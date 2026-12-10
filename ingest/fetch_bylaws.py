"""Fetch every bylaw-type act (and Constitutional Court decision) listed in
data/nn_index.jsonl into the NN cache (data/raw/), for the hierarchy sweep.

Order: bylaws from 2015 on (HTML + ELI JSON-LD, newest first), then
Constitutional Court decisions (HTML), then bylaws before 2015 (HTML only:
NN has no ELI metadata for them). Resumable: cached responses are skipped.
Stays under the NN limit through nn._request (0.4 s between live requests).

Then laws (titles starting Zakon / Odluka o proglašenju Zakona) not yet cached.
Two worker threads share nn's slot clock, so starts stay >= 0.4 s apart.

Usage: python -I -X utf8 ingest/fetch_bylaws.py [--only bylaws|usrh|laws|old] [--workers 2]
"""
from __future__ import annotations

import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nn  # noqa: E402

LOG = nn.ROOT / "data" / "fetch_bylaws.log"
BYLAW_PREFIX = ("pravilnik", "uredba", "naredba", "naputak", "uputa", "upute", "pravila",
                "kodeks", "metodologij", "tarif", "standard", "poslovnik", "statut")
USRH_PREFIX = ("odluka ustavnog suda", "rješenje ustavnog suda")


def kind(title: str) -> str | None:
    t = title.strip().lower()
    if t.startswith(("zakon", "odluka o proglašenju zakona")):
        return "law"
    if t.startswith(USRH_PREFIX):
        return "usrh"
    if t.startswith(BYLAW_PREFIX):
        return "bylaw"
    return None


def key(eli: str) -> tuple[int, int, int]:
    y, i, a = eli.split("/")
    return int(y), int(i), int(a)


def log(msg: str) -> None:
    with LOG.open("a", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + msg + "\n")


def one(eli: str, with_md: bool) -> str | None:
    try:
        nn.html(eli)
        if with_md:
            nn.metadata(eli)
    except Exception as e:  # keep going; failures are logged and retried on the next run
        return f"{type(e).__name__}: {e}"
    return None


def main(only: str | None, workers: int) -> None:
    rows = [json.loads(l) for l in (nn.ROOT / "data" / "nn_index.jsonl").read_text(encoding="utf-8").splitlines()]
    new_b, usrh, old_b, laws = [], [], [], []
    for r in rows:
        k = kind(r["title"])
        if k == "usrh":   # review of laws (U-I) and bylaws (U-II) first, constitutional complaints (U-III) last
            usrh.append((0 if re.search(r"U\s*[-/]\s*(?:I|II)\b|U\s*[-/]\s*(?:VII|VIII|IX|X)", r["title"]) else
                         1 if not re.search(r"U\s*[-/]\s*III", r["title"]) else 2, r["eli"]))
        elif k == "law":
            laws.append(r["eli"])
        elif k == "bylaw":
            (new_b if key(r["eli"])[0] >= 2015 else old_b).append(r["eli"])
    plan = []   # laws first: the law corpus is the yardstick for every bylaw check
    if only in (None, "laws"):
        plan += [(e, key(e)[0] >= 2015) for e in sorted(laws, key=key, reverse=True)]
    if only in (None, "bylaws"):
        plan += [(e, True) for e in sorted(new_b, key=key, reverse=True)]
    if only in (None, "usrh"):
        plan += [(e, False) for _, e in sorted(usrh, key=lambda x: (x[0], tuple(-v for v in key(x[1]))))]
    if only in (None, "old"):
        plan += [(e, False) for e in sorted(old_b, key=key, reverse=True)]
    log(f"start: {len(plan)} acts ({len(new_b)} bylaws 2015+, {len(usrh)} USRH, {len(laws)} laws, {len(old_b)} bylaws pre-2015), {workers} workers")
    errs = 0
    t0 = time.monotonic()
    with ThreadPoolExecutor(max_workers=workers) as ex:
        results = ex.map(lambda p: (p[0], one(*p)), plan)
        for n, (eli, err) in enumerate(results, 1):
            if err:
                errs += 1
                log(f"ERR {eli}: {err}")
            if n % 250 == 0:
                log(f"{n}/{len(plan)} done, {errs} errors, {time.monotonic() - t0:.0f}s")
    log(f"finished: {len(plan)} acts, {errs} errors, {time.monotonic() - t0:.0f}s")


if __name__ == "__main__":
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 2
    main(only, workers)
