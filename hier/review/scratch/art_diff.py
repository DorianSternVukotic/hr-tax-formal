"""Word diff of one article between two builds: art_diff.py <old corpus dir> slug version art"""
import difflib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
old, slug, ver, num = Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
get = lambda d: next((" ".join(a["paras"]) for a in json.loads((d / slug / "versions" / f"{ver}.json").read_text(encoding="utf-8"))["articles"] if a["num"] == num), "")
a, b = get(old).split(), get(ROOT / "sweep" / "corpus").split()
for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b).get_opcodes():
    if op != "equal":
        print(f"  ...{' '.join(a[max(0, i1 - 6):i1])} [-{' '.join(a[i1:i2])}-] {{+{' '.join(b[j1:j2])}+}} {' '.join(a[i2:i2 + 4])}...")
