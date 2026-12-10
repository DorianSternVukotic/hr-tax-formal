"""Plan row inserts for the 'All findings' tab: new rows in allf/ (not in allf_prev/) go after their
predecessor row in the same table. Usage: plan_allf.py <saved read file of the tab>"""
import html
import json
import re
import sys
from pathlib import Path

H = Path(__file__).parent
a = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
t = a[1]["text"] if isinstance(a, list) else json.dumps(a)
(H / "doc_allf_r5.txt").write_text(t, encoding="utf-8")
d = json.JSONDecoder().raw_decode(t)[0]
data = d.get("data", d)
print("complete:", data.get("complete"), "rev:", data.get("rev"))
xml = data["xml"]

TABLES = {"00": ".853", "01": ".10986", "02": ".21049", "03": ".28558", "04": ".42867",
          "05": ".44537", "06": ".68081", "07": ".84341", "08": ".100233", "09": ".113150"}


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


tables = {}
for m in re.finditer(r"<table\s+id='([^']+)'[^>]*>(.*?)</table>", xml, re.S):
    rows = []
    for r in re.finditer(r"<row id='([^']+)'[^>]*>(.*?)</row>", m.group(2), re.S):
        cells = [norm(html.unescape(re.sub(r"<[^>]+>", "", c))) for c in re.findall(r"<cell[^>]*>(.*?)</cell>", r.group(2), re.S)]
        rows.append((r.group(1), cells))
    tables[m.group(1)] = rows
print("tables:", len(tables))
# sample raw xml of the first data row of table .853
m = re.search(r"<table\s+id='[^']*\.853'[^>]*>(.*?)</table>", xml, re.S)
rr = re.findall(r"<row id='[^']+'[^>]*>.*?</row>", m.group(1), re.S)
print("sample row xml:", rr[1][:900])


def chunk_rows(f):
    out = []
    for line in f.read_text(encoding="utf-8").splitlines():
        if line.startswith("| ") and not line.startswith("| ---") and not line.startswith("| Key"):
            out.append([norm(c) for c in line.strip()[1:-1].split(" | ")])
    return out


plan = []
for f in sorted((H / "allf").glob("*.md")):
    pre = f.name[:2]
    if pre not in TABLES:
        continue
    tid = next(k for k in tables if k.endswith(TABLES[pre]))
    doc_keys = {c[0]: rid for rid, c in tables[tid][1:]}
    prev = {tuple(r) for r in chunk_rows(H / "allf_prev" / f.name)} if (H / "allf_prev" / f.name).exists() else set()
    rows = chunk_rows(f)
    group, anchor = [], None
    last_old = tables[tid][0][0]  # header row
    for r in rows:
        if tuple(r) in prev:
            if group:
                plan.append({"table": tid, "after": last_old, "rows": group})
                group = []
            if r[0] not in doc_keys:
                print("WARN old row not in doc:", f.name, r[0])
            else:
                last_old = doc_keys[r[0]]
        else:
            group.append(r)
    if group:
        plan.append({"table": tid, "after": last_old, "rows": group})
    print(f.name, tid, "doc rows", len(tables[tid]) - 1, "chunk rows", len(rows), "new", sum(1 for r in rows if tuple(r) not in prev))
(H / "allf_plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
print("groups:", len(plan), "rows:", sum(len(p["rows"]) for p in plan))
# non-table blocks with counts to update
for m in re.finditer(r"<paragraph\s+id='([^']+)'([^>]*)>(.*?)</paragraph>", xml, re.S):
    txt = norm(re.sub(r"<[^>]+>", "", m.group(3)))
    if re.search(r"\(\d+\)$|findings in|602|214", txt):
        h = re.search(r"h='([0-9a-f]+)'", m.group(2))
        print(m.group(1), h and h.group(1), "|", txt[:300])
