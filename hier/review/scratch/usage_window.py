"""Tokens spent (all transcripts of the session) between two UTC timestamps, to calibrate usage-% per token.
Usage: python -I -X utf8 hier/review/scratch/usage_window.py 2026-12-04T18:35:21Z 2026-12-04T21:50:54Z
"""
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HIER))
import token_usage as T  # noqa: E402

a, b = sys.argv[1], sys.argv[2]
tot = {k: 0 for k in T.FIELDS}
n = 0
files = [T.TDIR / f"{T.SESSION}.jsonl"] + sorted((T.TDIR / T.SESSION).rglob("*.jsonl"))
for f in files:
    for ts, _model, u in T.requests(f, a):
        if ts > b:
            continue
        n += 1
        for k in T.FIELDS:
            tot[k] += u.get(k) or 0
print(n, "requests", {k: f"{v:,}" for k, v in tot.items()}, "total", f"{sum(tot.values()):,}")
