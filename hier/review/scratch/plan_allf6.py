"""Round 6: plan row inserts for the 'All findings' tab. New rows (in allf/, not in allf_prev/) go after their
predecessor row in the same doc table. Sections are matched by chunk heading, so split chunks
('(continued)') join their table. Usage: plan_allf6.py <saved read file>... [--ids extra_ids.json]
extra_ids.json: {"KEY": "full row id"} for rows not covered by the saved reads.
Writes allf6_plan.json: [{"table", "after_key", "after", "rows": [[5 cells]...]}]"""
import html
import json
import re
import sys
from pathlib import Path

H = Path(__file__).parent
P = "me2ay5kkxac"
args = sys.argv[1:]
extra = {}
if "--ids" in args:
    i = args.index("--ids")
    extra = json.loads(Path(args[i + 1]).read_text(encoding="utf-8"))
    args = args[:i] + args[i + 2:]

# doc table id per section (from the rev-55 outline)
SECT_TABLE = {
    ("high", "2025"): ".853", ("high", "2023"): ".10986", ("high", "2019"): ".21049", ("high", "2010"): ".28558",
    ("high", "1990"): ".42867",
    ("medium", "2025"): ".44537", ("medium", "2023"): ".68081", ("medium", "2019"): ".84341",
    ("medium", "2010"): ".100233", ("medium", "1990"): ".113150",
    ("low", "2025"): ".115130", ("low", "2023"): ".128974", ("low", "2019"): ".137165", ("low", "2010"): ".146568",
    ("low", "1990"): ".157172",
    ("laws", ""): ".159768",
}


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def sect_of(name):
    m = re.match(r"\d\d_(high|medium|low|laws)_?(\d{4})?", name)
    return (m.group(1), m.group(2) or "")


def chunk_rows(f):
    out = []
    for line in f.read_text(encoding="utf-8").splitlines():
        if line.startswith("| ") and not line.startswith("| ---") and not line.startswith("| Key") \
                and not line.startswith("| Area"):
            out.append([c.strip() for c in line.strip()[1:-1].split(" | ")])
    return out


def section_rows(folder):
    secs = {}
    for f in sorted((H / folder).glob("*.md")):
        secs.setdefault(sect_of(f.name), []).extend(chunk_rows(f))
    return secs


# doc rows from saved reads: key -> (table, row id), plus per-table header row id
keymap, heads, docrows = {}, {}, {}
for fn in args:
    a = json.loads(Path(fn).read_text(encoding="utf-8"))
    t = a[1]["text"] if isinstance(a, list) else json.dumps(a)
    data = json.JSONDecoder().raw_decode(t)[0]
    data = data.get("data", data)
    xml = data["xml"]
    print(Path(fn).name, "rev", data.get("rev"), "complete", data.get("complete"))
    for m in re.finditer(r"<table\s+id='([^']+)'[^>]*>(.*?)</table>", xml, re.S):
        tid = m.group(1)
        if tid.startswith(P):
            tid = tid[len(P):]
        for r in re.finditer(r"<row id='([^']+)'[^>]*>(.*?)</row>", m.group(2), re.S):
            cells = [norm(html.unescape(re.sub(r"<[^>]+>", "", c)))
                     for c in re.findall(r"<cell[^>]*>(.*?)</cell>", r.group(2), re.S)]
            rid = r.group(1) if r.group(1).startswith(P) else P + r.group(1)
            if cells and cells[0] in ("Key", "Area"):
                heads[tid] = rid
                continue
            docrows.setdefault(tid, []).append((rid, cells))
            if cells and tid != ".159768":
                if cells[0] in keymap and keymap[cells[0]][1] != rid:
                    print("WARN key twice in doc:", cells[0])
                keymap.setdefault(cells[0], (tid, rid))
for k, rid in extra.items():
    keymap.setdefault(k, ("?", rid))

new, prev = section_rows("allf"), section_rows("allf_prev")
assert set(new) == set(prev) == set(SECT_TABLE), (set(new) ^ set(SECT_TABLE))
plan, total = [], 0
allkeys = {}
for sec, rows in new.items():
    tid = SECT_TABLE[sec]
    for r in rows:
        if sec[0] != "laws":
            allkeys[r[0]] = allkeys.get(r[0], 0) + 1
    pset = {tuple(norm(c) for c in r) for r in prev[sec]}
    nset = {tuple(norm(c) for c in r) for r in rows}
    gone = [r for r in prev[sec] if tuple(norm(c) for c in r) not in nset]
    if gone:
        print("WARN rows removed from", sec, [r[0] for r in gone])
    # old-row order check
    old_order_new = [tuple(norm(c) for c in r) for r in rows if tuple(norm(c) for c in r) in pset]
    old_order_prev = [tuple(norm(c) for c in r) for r in prev[sec]]
    if old_order_new != old_order_prev:
        print("WARN old-row order differs in", sec)
    # doc vs prev check, where the doc rows were read
    if tid in docrows:
        drows = [tuple(c) for _, c in docrows[tid]]
        miss = [r for r in old_order_prev if r not in set(drows)]
        print(sec, tid, "doc rows read", len(drows), "prev", len(old_order_prev), "prev rows not in read", len(miss))
    group, anchor_key, anchor = [], "(header)", heads.get(tid)
    for r in rows:
        if tuple(norm(c) for c in r) in pset:
            if group:
                plan.append({"table": tid, "after_key": anchor_key, "after": anchor, "rows": group})
                total += len(group)
                group = []
            anchor_key = r[0] if sec[0] != "laws" else r[2]
            k = keymap.get(r[0])
            if k and k[0] not in ("?", tid):
                print("WARN key in other table", r[0], k, tid)
            anchor = k[1] if k else None
        else:
            assert len(r) == (5 if sec[0] != "laws" else 4), r
            group.append(r)
    if group:
        plan.append({"table": tid, "after_key": anchor_key, "after": anchor, "rows": group})
        total += len(group)
    nnew = len(rows) - len(old_order_new)
    if nnew:
        print(f"  {sec}: chunk rows {len(rows)} prev {len(prev[sec])} new {nnew}")
dups = {k: v for k, v in allkeys.items() if v > 1}
print("distinct keys", len(allkeys), "dup keys", dups)
(H / "allf6_plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
print("groups:", len(plan), "rows:", total)
for p in plan:
    print(" ", p["table"], "after", p["after_key"], p["after"], "->", [r[0] for r in p["rows"]])
