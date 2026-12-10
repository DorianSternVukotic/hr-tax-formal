"""Round 6: check the exported 'All findings' tab (allf_export.md, written by verify_export.py) against allf/:
every bylaw key exactly once, in the right section and in the same order; headings equal to the chunk headings."""
import re
from collections import Counter
from pathlib import Path

H = Path(__file__).parent


def sections(text, headings_from_chunks=False):
    out, sev, per = {}, None, None
    for line in text.splitlines():
        m = re.match(r"^## Bylaws: (\w+) severity", line)
        if m:
            sev = m.group(1)
            continue
        if line.startswith("## Laws in force"):
            sev, per = "laws", ""
            out.setdefault((sev, per), [])
            continue
        m = re.match(r"^### Published (.*?) \(\d+\)", line)
        if m:
            per = m.group(1)
            out.setdefault((sev, per), [])
            continue
        if line.startswith("|") and not re.match(r"^\|\s*:?-{3,}", line):
            key = line.strip("|").split("|")[0].strip()
            if key in ("Key", "Area"):
                continue
            out[(sev, per)].append(key)
    return out


src_text = "\n".join(f.read_text(encoding="utf-8") for f in sorted((H / "allf").glob("*.md")))
src = sections(src_text)
doc = sections((H / "allf_export.md").read_text(encoding="utf-8"))
ok = True
for k in src:
    if k[0] == "laws":
        continue
    if src[k] != doc.get(k):
        ok = False
        print("ORDER/CONTENT DIFF", k, len(src[k]), len(doc.get(k, [])))
        print("  missing", [x for x in src[k] if x not in doc.get(k, [])])
        print("  extra", [x for x in doc.get(k, []) if x not in src[k]])
dkeys = Counter(x for k, v in doc.items() if k[0] != "laws" for x in v)
skeys = Counter(x for k, v in src.items() if k[0] != "laws" for x in v)
print("doc bylaw keys", sum(dkeys.values()), "distinct", len(dkeys), "| src", sum(skeys.values()), "distinct", len(skeys))
print("keys more than once in doc:", [k for k, n in dkeys.items() if n > 1])
print("src keys missing in doc:", sorted(set(skeys) - set(dkeys)))
print("doc keys not in src:", sorted(set(dkeys) - set(skeys)))
print("laws rows doc", len(doc.get(("laws", ""), [])), "src", len(src.get(("laws", ""), [])))
print("sections equal in order:", ok)
