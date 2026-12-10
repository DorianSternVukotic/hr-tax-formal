import json
import re
import sys
from pathlib import Path

p = Path(sys.argv[1])
d = json.JSONDecoder().raw_decode(p.read_text(encoding="utf-8"))[0]
xml = d["data"]["xml"]
# top-level blocks: paragraph / table
for m in re.finditer(r"<(paragraph|table)\s+id='([^']+)'([^>]*)>(.*?)</\1>", xml, re.S):
    kind, pid, attrs, body = m.groups()
    txt = re.sub(r"<[^>]+>", "", body)
    txt = re.sub(r"\s+", " ", txt).strip()
    h = re.search(r"heading='(\d)'", attrs)
    tag = f"H{h.group(1)}" if h else ("T" if kind == "table" else "p")
    width = int(sys.argv[2]) if len(sys.argv) > 2 else 110
    print(f"{pid:22} {tag:3} {txt[:width]}")
