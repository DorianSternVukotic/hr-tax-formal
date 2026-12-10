import re
from pathlib import Path

D = Path(__file__).parent / "allf"
for fn in ("15_laws_1.md", "16_laws_2.md"):
    for i, l in enumerate((D / fn).read_text(encoding="utf-8").splitlines()):
        if not l.startswith("| ") or l.startswith("| Area") or l.startswith("| ---"):
            continue
        c = [x.strip() for x in l.strip("|").split(" | ")]
        prov = c[2].split("), ", 1)[-1]
        if "'" in prov or len(prov) >= 68 or re.search(r"\.\s+\S", prov):
            print(fn, i, "PROV=", prov[:90], "## DEF=", c[3][:80])
