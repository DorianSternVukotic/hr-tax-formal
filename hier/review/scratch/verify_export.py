"""Compare an exported (markdown, base64) 'All findings' tab with the source chunks in allf/."""
import base64
import difflib
import json
import re
import sys
from pathlib import Path

raw = Path(sys.argv[1]).read_text(encoding="utf-8")
try:
    d = json.JSONDecoder().raw_decode(raw)[0]
except Exception:
    d = None


def find_b64(o):
    if isinstance(o, str) and len(o) > 1000:
        return o
    if isinstance(o, dict):
        for v in o.values():
            r = find_b64(v)
            if r:
                return r
    if isinstance(o, list):
        for v in o:
            r = find_b64(v)
            if r:
                return r
    return None


b64 = find_b64(d) if d is not None else raw.strip()
md = base64.b64decode(b64).decode("utf-8")
(Path(__file__).parent / "allf_export.md").write_text(md, encoding="utf-8")


def norm(s: str) -> str:
    s = s.replace("\\|", "/").replace("\\", "")
    s = re.sub(r"[*_`]", "", s)
    return re.sub(r"\s+", " ", s).strip()


def rows(text: str):
    out = []
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("|") and not re.match(r"^\|\s*:?-{3,}", line):
            cells = [norm(c) for c in line.strip("|").split("|")]
            out.append(tuple(cells))
    return out


doc = rows(md)
src = []
for f in sorted((Path(__file__).parent / "allf").glob("*.md")):
    src += rows(f.read_text(encoding="utf-8"))
hdr = lambda r: r and r[0] in ("Key", "Area")
doc = [r for r in doc if not hdr(r)]
src = [r for r in src if not hdr(r)]
ds, ss = set(doc), set(src)
missing = [r for r in src if r not in ds]
extra = [r for r in doc if r not in ss]
print("doc rows", len(doc), "src rows", len(src), "missing", len(missing), "extra", len(extra))
ex = [" | ".join(r) for r in extra]
for r in missing:
    a = " | ".join(r)
    c = difflib.get_close_matches(a, ex, n=1, cutoff=0.5)
    print("\nSRC:", a[:200])
    if c:
        sm = difflib.SequenceMatcher(None, a, c[0])
        for op, i1, i2, j1, j2 in sm.get_opcodes():
            if op != "equal":
                print(f"   {op}: src[{a[max(0, i1 - 20):i2 + 20]!r}] doc[{c[0][max(0, j1 - 20):j2 + 20]!r}]")
    else:
        print("   no close doc row")
