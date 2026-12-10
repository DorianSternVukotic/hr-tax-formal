"""Data for reviewing the law-grouped method: reviewer precision, rejection causes, cost per stage."""
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

R = Path(__file__).resolve().parents[1]
raw, adj = {}, {}
for f in sorted((R / "lawgroup_out").glob("G*.json")):
    for k, x in enumerate(json.loads(f.read_text(encoding="utf-8"))):
        raw[f"{f.stem}-{k:02d}"] = x
for f in sorted((R / "lawgroup_adjudicate").glob("out_G*.json")):
    for x in json.loads(f.read_text(encoding="utf-8")):
        adj[x["key"]] = x

# 1. reviewer precision by reviewer severity x confidence (findings only, not lapse claims)
tab = defaultdict(Counter)
for k, x in raw.items():
    if x.get("category") == "none":
        continue
    a = adj.get(k)
    v = a["verdict"] if a else "not_adjudicated"
    tab[(x.get("severity"), x.get("confidence"))][v] += 1
print("reviewer sev/conf -> verdicts")
for key in sorted(tab, key=str):
    c = tab[key]
    n = sum(c[v] for v in ("CONFIRMED", "REJECTED", "UNSURE"))
    print(f"  {str(key):28} {dict(c)}  precision={c['CONFIRMED'] / n:.0%}" if n else f"  {key} {dict(c)}")

# severity drift: reviewer severity vs adjudicated severity
drift = Counter((raw[k].get("severity"), a.get("severity")) for k, a in adj.items()
                if k in raw and a.get("verdict") == "CONFIRMED" and raw[k].get("category") != "none")
print("severity reviewer->adjudicator:", dict(drift))

# 2. rejection causes (keyword heuristics on the adjudicator's reason)
CAUSES = [
    ("lapsed/repealed bylaw", r"repealed by|lapsed|spent|no longer in force|ceased"),
    ("stale law text / missed amendment", r"amend|renumber|deleted by|consolidated|replaced by|as rewritten|in force today|was changed"),
    ("authorisation exists", r"authoris|delegat|empower|basis in|express(ly)? (allows|provides)|ovlašt"),
    ("restates law / ZUP", r"restat|repeats|mirrors|copies|ZUP|general administrative"),
    ("EU law requires/allows it", r"Directive|Regulation|EU law|Euratom|Union"),
    ("instructional deadline / late bylaw", r"instructional"),
    ("misread / not in text", r"misread|does not say|not what|no such|does not exist|wrong reading|overstat"),
    ("policy choice / detail", r"policy|procedural detail|technical detail|within the (authoris|delegat)|discretion"),
]
cause = Counter()
first = Counter()
for k, a in adj.items():
    if a.get("verdict") != "REJECTED" or raw.get(k, {}).get("category") == "none":
        continue
    r = a.get("reason") or ""
    hits = [name for name, pat in CAUSES if re.search(pat, r, re.I)]
    for h in hits:
        cause[h] += 1
    first[hits[0] if hits else "other"] += 1
print("rejections:", sum(first.values()))
print("  any-mention:", dict(cause.most_common()))
print("  first cause:", dict(first.most_common()))

# stale consolidated text mentioned in any adjudication
stale = [k for k, a in adj.items() if re.search(r"our consolidated|consolidated (law )?text (is|was) (wrong|stale|out of date|missing)|UNVERIFIED.*(wrong|miss|stale)|still shows", a.get("reason") or "", re.I)]
print("adjudications saying our consolidated text was wrong:", len(stale), sorted({k.split('-')[0] for k in stale}))

# 3. cost per stage
tok = json.loads((R.parent / "out" / "token_usage.json").read_text(encoding="utf-8"))
cost = defaultdict(Counter)
for a in tok.get("agents", []):
    d = a.get("description") or ""
    m = re.search(r"(Law-group review|Adjudicate law-group) (G\d+)", d)
    if m:
        cost[m.group(2)][m.group(1)] += a["total"]
picks = json.loads((R / "lawgroup_bylaws.json").read_text(encoding="utf-8"))
nb = Counter(p["batch"] for p in picks)
nrows = Counter(k.split("-")[0] for k in adj)
tr = sum(c["Law-group review"] for c in cost.values())
ta = sum(c["Adjudicate law-group"] for c in cost.values())
print(f"review {tr/1e6:.0f}M, adjudication {ta/1e6:.0f}M, bylaws {sum(nb.values())}, adjudicated rows {len(adj)}")
print(f"  per bylaw review {tr/sum(nb.values())/1e6:.2f}M; per adjudicated row {ta/len(adj)/1e6:.2f}M")
lapses = sum(1 for x in raw.values() if x.get("category") == "none" and re.match(r"\s*(Lapsed|Repealed)", x.get("explanation") or ""))
print("lapse claims by reviewers:", lapses)
# rows per batch vs adj cost
for g in sorted(cost):
    c = cost[g]
    print(f"  {g}: bylaws {nb[g]}, rows {nrows[g]}, rev {c['Law-group review']/1e6:.1f}M, adj {c['Adjudicate law-group']/1e6:.1f}M,"
          f" adj/row {c['Adjudicate law-group']/max(nrows[g],1)/1e6:.2f}M")
