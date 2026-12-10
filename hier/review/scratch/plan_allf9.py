"""Round 9: new rows (allf vs allf_prev) grouped as consecutive runs with the predecessor key, per (severity, period)."""
import json
import re
from pathlib import Path

H = Path(__file__).parent


def parse(d):
    secs, sev, per = {}, None, None
    for f in sorted((H / d).glob("*.md")):
        for line in f.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^## Bylaws: (\w+) severity", line)
            if m:
                sev = m.group(1); continue
            if line.startswith("## Laws in force"):
                sev, per = "laws", ""; continue
            m = re.match(r"^### Published (.*?) \(\d+\)", line)
            if m:
                per = m.group(1); continue
            if sev == "laws":
                continue
            if line.startswith("|") and not re.match(r"^\|\s*:?-{3,}", line):
                c = [x.strip() for x in line.strip().strip("|").split("|")]
                if c[0] == "Key":
                    continue
                secs.setdefault((sev, per), []).append(c)
    return secs


new, old = parse("allf"), parse("allf_prev")
plan, n = [], 0
for k, rows in new.items():
    okeys = {r[0] for r in old.get(k, [])}
    prev, cur = "(header)", None
    for r in rows:
        if r[0] in okeys:
            prev = r[0]; cur = None
        else:
            if cur is None:
                cur = {"sev": k[0], "per": k[1], "after_key": prev, "rows": []}
                plan.append(cur)
            cur["rows"].append(r); n += 1
# keys removed / moved between sections
allold = {r[0] for v in old.values() for r in v}
allnew = {r[0] for v in new.values() for r in v}
print("removed", allold - allnew, "new", len(allnew - allold), "rows", n, "groups", len(plan))
for k in new:
    print(k, len(new[k]), len(old.get(k, [])))
(H / "allf9_plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
