"""Map finding keys to (table id, row id) across saved paged reads of the All findings tab.
Usage: ids_lookup.py <saved read file>... ; prints the anchors needed by the insert plan and writes allf_ids.json"""
import html
import json
import re
import sys
from pathlib import Path

H = Path(__file__).parent
keymap = {}
heads = {}
for fn in sys.argv[1:]:
    a = json.loads(Path(fn).read_text(encoding="utf-8"))
    t = a[1]["text"] if isinstance(a, list) else json.dumps(a)
    d = json.JSONDecoder().raw_decode(t)[0]
    data = d.get("data", d)
    xml = data["xml"]
    print(fn[-12:], "rev", data.get("rev"), "complete", data.get("complete"), "next", data.get("next"))
    for m in re.finditer(r"<table\s+id='([^']+)'[^>]*>(.*?)</table>", xml, re.S):
        tid = m.group(1)
        first = True
        for r in re.finditer(r"<row id='([^']+)'[^>]*>(.*?)</row>", m.group(2), re.S):
            c0 = re.search(r"<cell[^>]*>(.*?)</cell>", r.group(2), re.S)
            key = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", c0.group(1)))).strip() if c0 else ""
            if key == "Key":
                heads[tid] = r.group(1)
            keymap.setdefault(key, (tid, r.group(1)))
    # paragraphs with counts
    for m in re.finditer(r"<paragraph\s+id='([^']+)'([^>]*)>(.*?)</paragraph>", xml, re.S):
        txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", m.group(3))).strip()
        if re.search(r"\(\d+\)$|findings in|602|214", txt) and len(txt) < 700:
            h = re.search(r"h='([0-9a-f]+)'", m.group(2))
            print("  P", m.group(1), h and h.group(1), "|", txt[:400])
print("heads", heads)
want = sys.stdin.read().split() if not sys.stdin.isatty() else []
for k in want:
    print(k, keymap.get(k))
(H / "allf_ids.json").write_text(json.dumps({"keys": keymap, "heads": heads}, ensure_ascii=False), encoding="utf-8")
