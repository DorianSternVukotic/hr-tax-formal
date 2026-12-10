import json
import re
import sys
from pathlib import Path

p = Path(sys.argv[1])
d = json.JSONDecoder().raw_decode(p.read_text(encoding="utf-8"))[0]
xml = d["data"]["xml"]
for bid in sys.argv[2:]:
    m = re.search(r"<(paragraph|table)\s+id='" + re.escape(bid) + r"'([^>]*)>(.*?)</\1>", xml, re.S)
    if not m:
        print(bid, "NOT FOUND")
        continue
    kind, attrs, body = m.groups()
    h = re.search(r"h='([0-9a-f]+)'", attrs)
    print(f"== {bid} {kind} h={h.group(1) if h else None}")
    if kind == "table":
        for r in re.finditer(r"<row id='([^']+)'[^>]*>(.*?)</row>", body, re.S):
            cells = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", c)).strip()
                     for c in re.findall(r"<cell[^>]*>(.*?)</cell>", r.group(2), re.S)]
            print(f"  {r.group(1)}: " + " | ".join(cells))
    else:
        print("  " + re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", body)).strip())
