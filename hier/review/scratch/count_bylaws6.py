"""Count findings and distinct bylaws (by ELI in the Bylaw cell) per severity in allf/ and allf_prev/."""
import re
from pathlib import Path

H = Path(__file__).parent


def count(folder):
    sev_rows, sev_elis, all_elis, names = {}, {}, set(), set()
    for f in sorted((H / folder).glob("*.md")):
        m = re.match(r"\d\d_(high|medium|low|laws)", f.name)
        sev = m.group(1)
        if sev == "laws":
            continue
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.startswith("| ") and not line.startswith("| ---") and not line.startswith("| Key"):
                c = [x.strip() for x in line.strip()[1:-1].split(" | ")]
                e = re.search(r"\((\d{4}/\d+/\d+)\)\s*$", c[1])
                eli = e.group(1) if e else c[1]
                if not e:
                    print("  no ELI:", c[0], c[1])
                sev_rows[sev] = sev_rows.get(sev, 0) + 1
                sev_elis.setdefault(sev, set()).add(eli)
                all_elis.add(eli)
                names.add(c[1])
    print(folder, {s: (sev_rows[s], len(sev_elis[s])) for s in sev_rows}, "total", sum(sev_rows.values()),
          "distinct bylaws (ELI)", len(all_elis), "distinct bylaw cells", len(names))


count("allf_prev")
count("allf")
