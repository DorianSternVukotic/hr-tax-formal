"""Compare the 'All findings' tab as read back from the doc with the source chunks in allf/."""
import difflib
import html
import json
import re
import sys
from pathlib import Path

saved = Path(sys.argv[1])
d = json.JSONDecoder().raw_decode(saved.read_text(encoding="utf-8"))[0]
data = d.get("data", d)
print("complete:", data.get("complete"), "rev:", data.get("rev"))
xml = data["xml"]


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


doc_rows = []
for r in re.finditer(r"<row id='[^']+'[^>]*>(.*?)</row>", xml, re.S):
    cells = [norm(html.unescape(re.sub(r"<[^>]+>", "", c))) for c in re.findall(r"<cell[^>]*>(.*?)</cell>", r.group(1), re.S)]
    doc_rows.append(tuple(cells))

src_rows = []
for f in sorted((Path(__file__).parent / "allf").glob("*.md")):
    for line in f.read_text(encoding="utf-8").splitlines():
        if line.startswith("| ") and not line.startswith("| ---"):
            cells = tuple(norm(c) for c in line.strip()[1:-1].split(" | "))
            src_rows.append(cells)

doc_set = set(doc_rows)
src_set = set(src_rows)
headers = {r for r in src_rows if r[0] in ("Key", "Area")}
missing = [r for r in src_rows if r not in doc_set and r not in headers]
extra = [r for r in doc_rows if r not in src_set and r[0] not in ("Key", "Area")]
print("doc rows:", len(doc_rows), "source rows:", len(src_rows))
print("source rows not found verbatim in doc:", len(missing))
print("doc rows not in source:", len(extra))
by_key = {r[0] + r[2][:20]: r for r in extra}
for r in missing:
    cand = difflib.get_close_matches(" | ".join(r), [" | ".join(x) for x in extra], n=1, cutoff=0.6)
    print("\nSRC:", " | ".join(r)[:400])
    if cand:
        a, b = " | ".join(r), cand[0]
        sm = difflib.SequenceMatcher(None, a, b)
        for op, i1, i2, j1, j2 in sm.get_opcodes():
            if op != "equal":
                print(f"   {op}: src[{a[max(0, i1 - 25):i2 + 25]!r}] doc[{b[max(0, j1 - 25):j2 + 25]!r}]")
    else:
        print("   no close doc row")
