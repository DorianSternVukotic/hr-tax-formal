import re
from pathlib import Path
H = Path(__file__).parent
def rows(t):
    out = {}
    for line in t.splitlines():
        if line.startswith("|") and not re.match(r"^\|\s*:?-{3,}", line):
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            if c[0] not in ("Key", "Area"):
                out[c[0] if re.match(r"^[RSG]\d", c[0]) else tuple(c)] = c
    return out
src = rows("\n".join(f.read_text(encoding="utf-8") for f in sorted((H / "allf").glob("*.md"))))
doc = rows((H / "allf_export.md").read_text(encoding="utf-8"))
bad = [k for k, v in src.items() if isinstance(k, str) and doc.get(k) != v]
print("bylaw rows differing in content:", len(bad), [k for k in bad if k[:3] in ("G57","G58","G59","G60","G61")], sorted(set(k[:3] for k in bad)))
