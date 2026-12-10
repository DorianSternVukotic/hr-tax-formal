"""Fetch a handful of NN acts that verdicts marked as missing from the cache (one process, ~2 req/s).
Usage: python -I -X utf8 hier/review/scratch/fetch_missing.py ELI [ELI ...]
"""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "ingest"))
import nn  # noqa: E402

for eli in sys.argv[1:]:
    try:
        h = nn.html(eli)
        print(eli, "ok", len(h))
    except Exception as e:  # noqa: BLE001
        print(eli, "ERR", type(e).__name__, e)
    time.sleep(0.5)
