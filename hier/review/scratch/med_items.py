import json
import re
from pathlib import Path

p = Path(__file__).parent / "med_doc.txt"
d = json.JSONDecoder().raw_decode(p.read_text(encoding="utf-8"))[0]
xml = d["data"]["xml"]
blocks = []
for m in re.finditer(r"<(paragraph|table)\s+id='([^']+)'([^>]*)>(.*?)</\1>", xml, re.S):
    kind, pid, attrs, body = m.groups()
    txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", body)).strip()
    h = re.search(r"heading='(\d)'", attrs)
    blocks.append((int(h.group(1)) if h else 0, txt))
cur = None
items = []
for lvl, txt in blocks:
    if lvl == 3 and re.match(r"[A-E]\d+\.", txt):
        cur = {"id": txt.split(".")[0], "title": txt.split(".", 1)[1].strip(), "prov": None, "ocjena": None}
        items.append(cur)
        continue
    if lvl in (1, 2):
        cur = None
        continue
    if cur is not None:
        if cur["prov"] is None:
            cur["prov"] = txt[:160]
        m = re.match(r"Ocjena:\s*([^.]+)\.", txt)
        if m and cur["ocjena"] is None:
            cur["ocjena"] = m.group(1)
for it in items:
    print(f"{it['id']:4} | {it['ocjena']} | {it['prov']} | {it['title']}")
print(len(items))
