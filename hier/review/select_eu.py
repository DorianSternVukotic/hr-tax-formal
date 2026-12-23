"""Batches for the review against EU law, from the citations (eu_refs.json, eu_refs_bylaws.json) and eu_acts.json.

Pairs: a law and the directives / framework decisions named in its opening articles (čl. 1-3), plus regulations it says
it implements there; a bylaw and the EU acts it says it transposes or implements. Left out: purely amending EU acts
(their content is in the consolidated text of the act they amend), acts with no text in the cache, EU acts repealed
without a replacement, bylaws whose status is not "in_force?". For a repealed act the replacement is compared.
Bylaws join the batch of their parent law when they share an EU act with it; the rest are grouped by first EU act.

Limits per batch: MAX_EU EU acts, MAX_LAWS laws, MAX_BYLAWS bylaws. Tiers: 1 = laws with directives, 2 = bylaws
without such a law, 3 = laws that only implement regulations.
Already planned pairs (eu_batches.json) are not planned again.

Usage:  python -I -X utf8 hier/review/select_eu.py            only counts
        python -I -X utf8 hier/review/select_eu.py add 1 [N]  append (the first N of) tier 1 to eu_batches.json
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "hier")]
import common as C  # noqa: E402
import eu_text as T  # noqa: E402

MAX_EU, MAX_LAWS, MAX_BYLAWS = 5, 3, 4
OPENING = {"1", "2", "3", "1a", "1.a", "2a", "2.a"}
# the title's subject, right after the date, is amending another act: "... od 31. ožujka 2004. o izmjeni Direktive ..."
AMENDING = re.compile(r"(?:19|20)\d\d\.?\s+(?:o\s+(?:\w+\s+)?izmjen(?:i|ama)\b|koj(?:om|im|a)\s+se\s+(?:\w+\s+){0,3}?(?:mijenja|izmjenjuj|mijenjaju)\w*)", re.I)
EU = json.loads((C.OUT / "eu_acts.json").read_text(encoding="utf-8"))
NEED_TEXT = "--any-text" not in sys.argv


def usable(celex: str) -> list[str]:
    """The act itself, or what replaced it; [] when there is nothing to compare."""
    a = EU.get(celex)
    if not a or celex[5] not in "LFR":
        return []
    if AMENDING.search((a.get("title") or "")[:300]):
        return []
    if a["force"] == "0":
        reps = [r for r in a["repealed_by"] + a["implicitly_repealed_by"] if EU.get(r, {}).get("force") == "1" and r[5] in "LFR"]
        return [r for r in reps[:1] if T.file_of(r) or not NEED_TEXT]
    return [celex] if T.file_of(celex) or not NEED_TEXT else []


def chunks(xs: list, n: int) -> list[list]:
    return [xs[i:i + n] for i in range(0, len(xs), n)]


def plan() -> tuple[list[dict], list[dict]]:
    laws_ok = {l["slug"] for l in C.in_force_laws()}
    done = json.loads((HERE / "eu_batches.json").read_text(encoding="utf-8")) if (HERE / "eu_batches.json").exists() else {}
    had = {(x, c) for b in done.values() for x in b.get("laws", []) + b.get("bylaws", []) for c in b["eu"]}
    lp: dict[str, dict[str, int]] = defaultdict(dict)
    for r in json.loads((C.OUT / "eu_refs.json").read_text(encoding="utf-8")):
        if r["slug"] in laws_ok and r["art"] in OPENING:
            for c in usable(r["celex"]):
                if (r["slug"], c) not in had:
                    lp[r["slug"]][c] = lp[r["slug"]].get(c, 0) + (10 if r["celex"][5] in "LF" else 1)
    cat = {b["eli"]: b for b in json.loads((C.OUT / "bylaws.json").read_text(encoding="utf-8"))}
    bp: dict[str, set[str]] = defaultdict(set)
    for r in json.loads((C.OUT / "eu_refs_bylaws.json").read_text(encoding="utf-8")):
        if r["transposes"]:
            bp[r["eli"]] |= {c for c in usable(r["celex"]) if (r["eli"], c) not in had}
    bp = {e: s for e, s in bp.items() if s}
    left = dict(bp)
    one: list[dict] = []
    for slug in sorted(lp, key=lambda s: -sum(lp[s].values())):
        acts = sorted(lp[slug], key=lambda c: (-lp[slug][c], c))
        for part in chunks(acts, MAX_EU):
            kids = [e for e in left if any(x.get("law_slug") == slug for x in cat[e]["basis"]) and left[e] & set(part)]
            kids = sorted(kids, key=lambda e: -len(left[e] & set(part)))[:MAX_BYLAWS]
            for e in kids:
                left[e] = left[e] - set(part)
                if not left[e]:
                    del left[e]
            one.append({"topic": slug, "laws": [slug], "bylaws": kids, "eu": part})
    # small law batches with one EU act and no bylaws can share
    small = [b for b in one if len(b["eu"]) == 1 and not b["bylaws"]]
    one = [b for b in one if b not in small]
    for part in chunks(small, MAX_LAWS):
        one.append({"topic": "; ".join(b["topic"] for b in part), "laws": [b["laws"][0] for b in part], "bylaws": [],
                    "eu": sorted({c for b in part for c in b["eu"]})})
    two: list[dict] = []
    group: dict[str, list[str]] = defaultdict(list)
    for e in left:
        slug = next((x.get("law_slug") for x in cat[e]["basis"] if x.get("law_slug")), "-")
        group[slug].append(e)
    pack = {"bylaws": [], "eu": set(), "topic": set()}

    def flush() -> None:
        if pack["bylaws"]:
            two.append({"topic": "; ".join(sorted(pack["topic"]))[:120], "laws": [], "bylaws": list(pack["bylaws"]), "eu": sorted(pack["eu"])})
        pack["bylaws"], pack["eu"], pack["topic"] = [], set(), set()

    for slug in sorted(group):
        for e in sorted(group[slug], key=lambda e: sorted(left[e])):
            acts = set(sorted(left[e], key=lambda c: (c[5] != "L", c))[:MAX_EU])
            if len(pack["bylaws"]) >= MAX_BYLAWS or len(pack["eu"] | acts) > MAX_EU + 1:
                flush()
            pack["bylaws"].append(e)
            pack["eu"] |= acts
            pack["topic"].add(slug)
    flush()
    return one, two


def main() -> None:
    laws, two = plan()
    one = [b for b in laws if any(c[5] in "LF" for c in b["eu"])]
    three = [b for b in laws if b not in one]
    for name, t in (("tier 1 (laws, directives)", one), ("tier 2 (bylaws)", two), ("tier 3 (laws, regulations only)", three)):
        print(name, len(t), "batches;", len({s for b in t for s in b["laws"]}), "laws,", len({e for b in t for e in b["bylaws"]}), "bylaws,",
              len({c for b in t for c in b["eu"]}), "EU acts; EU acts per batch", sorted(Counter(len(b["eu"]) for b in t).items()))
    if len(sys.argv) > 2 and sys.argv[1] == "add":
        t = (one, two, three)[int(sys.argv[2]) - 1]
        if len(sys.argv) > 3 and sys.argv[3].isdigit():
            t = t[:int(sys.argv[3])]
        p = HERE / "eu_batches.json"
        d = json.loads(p.read_text(encoding="utf-8"))
        n = max(int(k[1:]) for k in d)
        for i, b in enumerate(t, n + 1):
            d[f"E{i:02d}"] = b
        p.write_text("{\n" + ",\n".join(f' {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}' for k, v in d.items()) + "\n}\n", encoding="utf-8")
        print("added", len(t), f"E{n + 1:02d}-E{n + len(t):02d}")


if __name__ == "__main__":
    main()
