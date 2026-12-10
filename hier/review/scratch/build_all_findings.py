"""Build markdown chunks for the 'All findings' tab of the private report doc.

Output: hier/review/scratch/allf/NN_<name>.md (each one section: a heading and one pipe table, <= ~26 KB)
        hier/review/scratch/allf/index.json (chunk order, sizes, row counts)
"""
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
REP = HERE.parents[1] / "out" / "report"
OUT = HERE / "allf"
OUT.mkdir(exist_ok=True)
for f in OUT.glob("*.md"):
    f.unlink()

STRENGTH = {"sigurno": "Clear", "argument": "Argument", "pitanje": "Open question"}
MAX = 26000


def cell(s: str) -> str:
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    return s.replace("|", "/")


def short_title(t: str, n: int = 60) -> str:
    t = cell(t)
    return t if len(t) <= n else t[: n - 1].rstrip() + "…"


def eli_key(e: str):
    try:
        y, i, n = (int(p) for p in e.split("/"))
        return (-y, -i, -n)
    except Exception:
        return (0, 0, 0)


rows = []
for f in ("final_bylaw_findings.json", "final_scale_findings.json", "final_lawgroup_findings.json"):
    for x in json.loads((REP / f).read_text(encoding="utf-8")):
        rows.append(x)

PERIODS = [("2025–2026", 2025, 2026), ("2023–2024", 2023, 2024), ("2019–2022", 2019, 2022),
           ("2010–2018", 2010, 2018), ("before 2010", 1990, 2009)]
HEAD = "| Key | Bylaw (NN) | Provision | Finding | Strength |\n| --- | --- | --- | --- | --- |\n"


def row_md(x) -> str:
    one = cell(x.get("one_line"))
    if len(one) > 300:
        one = one[:299].rstrip() + "…"
    return (f"| {x['key']} | {short_title(x.get('title'))} ({x['bylaw']}) | {cell(x.get('bylaw_provision'))[:60]} | "
            f"{one} | {STRENGTH.get(x.get('confidence'), cell(x.get('confidence')))} |\n")


chunks = []


def emit(name: str, heading: str, intro: str, body_rows: list[str]):
    """One or more chunks: heading + intro + table; split tables over MAX with '(continued)'."""
    part, size, k = [], 0, 0
    pieces = []
    for r in body_rows:
        if part and size + len(r) > MAX:
            pieces.append(part)
            part, size = [], 0
        part.append(r)
        size += len(r)
    if part:
        pieces.append(part)
    for i, p in enumerate(pieces):
        h = heading if i == 0 else heading + " (continued)"
        text = h + "\n\n" + (intro + "\n\n" if intro and i == 0 else "") + HEAD + "".join(p)
        fn = OUT / f"{len(chunks):02d}_{name}{'_' + str(i + 1) if len(pieces) > 1 else ''}.md"
        fn.write_text(text.rstrip("\n"), encoding="utf-8")
        chunks.append({"file": fn.name, "bytes": len(text.encode("utf-8")), "rows": len(p), "heading": h})


for sev, label in (("high", "High severity"), ("medium", "Medium severity"), ("low", "Low severity")):
    xs = sorted([x for x in rows if x.get("severity") == sev], key=lambda x: (eli_key(x["bylaw"]), x["key"]))
    n_by = len({x["bylaw"] for x in xs})
    first = True
    for plabel, a, b in PERIODS:
        ys = [x for x in xs if a <= int(x["bylaw"].split("/")[0]) <= b]
        if not ys:
            continue
        heading = (f"## Bylaws: {label.lower()} ({len(xs)} findings in {n_by} bylaws)\n\n### Published {plabel} ({len(ys)})"
                   if first else f"### Published {plabel} ({len(ys)})")
        first = False
        emit(f"{sev}_{a}", heading, "", [row_md(x) for x in ys])

# laws in force: CONFIRMED items of Appendix B (duplicates of another item left out)
b = (REP / "appendix_B_laws.md").read_text(encoding="utf-8")
laws = []
sec = None
for line in b.splitlines():
    m = re.match(r"##\s+(B\d+)\.\s+(.*)", line)
    if m:
        sec = m.group(2).strip()
        continue
    m = re.match(r"- \*\*CONFIRMED, (\w+)\*\*: NN (\S+) (.*)", line)
    if not m:
        continue
    sev, eli, rest = m.groups()
    if sev == "None":   # B4: confirmations that our catalogue missed a repeal, not defects in the law
        continue
    if re.search(r"\bDuplicate of\b", rest[:400]):
        continue
    # provision runs to the first '. ' followed by a capital letter (explanation start)
    mm = re.match(r"(.*?\.)\s+(?=[A-Z][a-z'])(.*)", rest)
    prov, expl = (mm.group(1), mm.group(2)) if mm else ("", rest)
    expl = cell(expl)
    sents = re.split(r"(?<=[.;])\s+(?=[A-Z'])", expl)
    short = sents[0]
    if len(short) < 140 and len(sents) > 1:
        short += " " + sents[1]
    if len(short) > 320:
        short = short[:319].rstrip() + "…"
    laws.append({"sev": sev, "eli": eli, "prov": cell(prov)[:70], "text": short, "sec": sec})
TITLES = {}
need = {r["eli"] for r in laws}
with open(HERE.parents[2] / "data" / "nn_index.jsonl", encoding="utf-8") as fh:
    for line in fh:
        x = json.loads(line)
        if x.get("eli") in need:
            TITLES[x["eli"]] = x.get("title") or ""


def law_title(e: str) -> str:
    t = cell(TITLES.get(e, ""))
    t = t[:1] + t[1:].lower() if t.isupper() else t
    return short_title(t, 70)


LHEAD = "| Area | Severity | Law (NN), provision | Defect |\n| --- | --- | --- | --- |\n"
order = {"high": 0, "medium": 1, "low": 2}
laws.sort(key=lambda r: (order.get(r["sev"], 3), r["sec"] or "", eli_key(r["eli"])))
lrows = [f"| {cell(r['sec'])} | {r['sev'].capitalize()} | {law_title(r['eli'])} ({r['eli']}), {r['prov'].rstrip('.')} | "
         f"{r['text']} |\n" for r in laws]
part, size, pieces = [], 0, []
for r in lrows:
    if part and size + len(r) > MAX:
        pieces.append(part)
        part, size = [], 0
    part.append(r)
    size += len(r)
if part:
    pieces.append(part)
for i, p in enumerate(pieces):
    h = f"## Laws in force ({len(laws)} distinct defects)" if i == 0 else f"## Laws in force (continued)"
    intro = ("Each was verified against every NN act that touched the provision. Of the 87 confirmed, "
             f"{87 - len(laws)} were the same defect found by two checks and appear once. Items fixed later are left "
             "out. Quotes are in Appendix B.") if i == 0 else ""
    text = h + "\n\n" + (intro + "\n\n" if intro else "") + LHEAD + "".join(p)
    fn = OUT / f"{len(chunks):02d}_laws_{i + 1}.md"
    fn.write_text(text.rstrip("\n"), encoding="utf-8")
    chunks.append({"file": fn.name, "bytes": len(text.encode("utf-8")), "rows": len(p), "heading": h})

(OUT / "index.json").write_text(json.dumps(chunks, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(chunks, ensure_ascii=False, indent=1))
print("bylaw rows", len(rows), Counter(x.get("severity") for x in rows), "law rows", len(laws),
      Counter(r["sev"] for r in laws), "total bytes", sum(c["bytes"] for c in chunks))
