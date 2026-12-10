"""Article ranges deleted by an amendment, checked against the findings.

  python -I -X utf8 sweep/range_delete_check.py

'Članak 22.a, članak 24. i članci od 26. do 31.b … brišu se' deletes every
article from 26 to 31.b, lettered ones included (26.a, 31.a, 31.b).  The
consolidator's number-list parser expands such a range to the plain numbers
26-31 only, so lettered articles inside it stay in our versions (found by
zakon.hr cross-check of S-Cecda6c38).  A deletion that stops at the first
article it cannot find leaves the rest of the range standing as well.

For every range deletion in every law's application log, the version that
deletion produced is searched for articles inside the range that still have
text.  A finding resting on such an article (its citing article or its target)
after the deletion took effect is listed.  Writes
sweep/out/range_delete_check.json.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "sweep" / "out" / "range_delete_check.json"
L = r"(?:\s?([a-z])(?![a-zčćšžđ]))?"
RANGE = re.compile(r"\bčlan(?:ci|aka|ke|ak)\s+(?:od\s+)?(\d+)\.?" + L + r"\.?\s*(?:do|–|-|—)\s*(\d+)\.?" + L + r"\.?", re.I)


def key(num: str) -> tuple[int, str] | None:
    m = re.match(r"^(\d+)\.?([a-z]?)$", num.strip().lower())
    return (int(m.group(1)), m.group(2)) if m else None


def alive(a: dict) -> bool:
    paras = [p.strip() for p in a.get("paras", []) if p.strip()]
    return bool(paras) and not (len(paras) == 1 and re.match(r"^(brisan|brisano|prestao|prestaje)", paras[0].lower()))


def main() -> None:
    findings = json.loads((ROOT / "sweep" / "findings.json").read_text(encoding="utf-8"))
    cands = {c["cid"]: c for c in json.loads((ROOT / "sweep" / "out" / "candidates.json").read_text(encoding="utf-8"))}
    by_law: dict = {}
    for f in findings:
        by_law.setdefault(f["act"], []).append(f)
    leftovers, hits, n_ranges = [], [], 0
    for d in sorted((ROOT / "sweep" / "corpus").iterdir()):
        lp = d / "log.json"
        if not lp.exists():
            continue
        vs = sorted((d / "versions").glob("*.json"))
        for e in json.loads(lp.read_text(encoding="utf-8")):
            t = e.get("text") or ""
            if not re.search(r"briš[eu]\s+se", t):
                continue
            for m in RANGE.finditer(t):
                # the range must be what is deleted, not a stavak range inside an article
                if re.search(r"stav|točk|alinej", t[m.end():m.end() + 25]):
                    continue
                lo, hi = (int(m.group(1)), m.group(2) or ""), (int(m.group(3)), m.group(4) or "")
                if not (lo < hi) or hi[0] - lo[0] > 400:
                    continue
                n_ranges += 1
                after = [v for v in vs if v.stem >= (e.get("eff") or "")]
                if not after:
                    continue
                ver = json.loads(after[0].read_text(encoding="utf-8"))
                left = [a["num"] for a in ver["articles"]
                        if (k := key(a["num"])) and lo <= k <= hi and alive(a)]
                if not left:
                    continue
                rec = {"law": d.name, "amend": e.get("amend"), "eff": e.get("eff"), "status": e.get("status"),
                       "range": m.group(0), "left_standing": left, "text": t[:300]}
                leftovers.append(rec)
                for f in by_law.get(d.name, []):
                    c = cands.get(f.get("cid") or "", {})
                    spec = f.get("cert") or {}
                    arts = set()
                    for a in (c.get("art"), (spec.get("citing") or {}).get("art"), spec.get("art"),
                              spec.get("num") if spec.get("type") in ("ref_article_deleted", "ref_article_absent") else None):
                        if a:
                            arts.add(str(a).replace(".", "").lower())
                    for a in re.findall(r"čl\.\s*(\d+\.?\s?[a-z]?)\b", f.get("where") or ""):
                        arts.add(a.replace(".", "").replace(" ", "").lower())
                    both = sorted(arts & {x.replace(".", "").lower() for x in left})
                    end = (f.get("period") or "").split("–")[-1].strip()
                    if both and (end in ("today", "") or end >= (e.get("eff") or "")):
                        hits.append({"finding": f["id"], "live": f.get("live"), "period": f.get("period"),
                                     "arts": both, **{k: rec[k] for k in ("amend", "eff", "range", "status")}})
    # second pass: any deletion of whole articles the consolidator did not apply (unparsed or failed)
    singles = []
    for d in sorted((ROOT / "sweep" / "corpus").iterdir()):
        lp = d / "log.json"
        if not lp.exists() or d.name not in by_law:
            continue
        vs = sorted((d / "versions").glob("*.json"))
        for e in json.loads(lp.read_text(encoding="utf-8")):
            t = (e.get("text") or "").strip()
            if e.get("status") == "applied" or not re.search(r"briš[eu]\s+se", t):
                continue
            head = re.split(r"briš[eu]\s+se", t)[0]
            if re.match(r"^U\s+član", head) or re.search(r"stav|točk|alinej|riječ|podtočk", head, re.I):
                continue
            nums = {n + l for n, l in re.findall(r"(\d+)\.?\s?([a-z])?(?![a-zčćšžđ\d])", head)}
            after = [v for v in vs if v.stem >= (e.get("eff") or "")]
            if not nums or not after:
                continue
            ver = json.loads(after[0].read_text(encoding="utf-8"))
            left = sorted(a["num"].replace(".", "").lower() for a in ver["articles"]
                          if a["num"].replace(".", "").lower() in nums and alive(a))
            for f in by_law[d.name]:
                spec = f.get("cert") or {}
                c = cands.get(f.get("cid") or "", {})
                cit = {str(x).replace(".", "").lower() for x in (c.get("art"), (spec.get("citing") or {}).get("art")) if x}
                both = sorted(cit & set(left))
                end = (f.get("period") or "").split("–")[-1].strip()
                if both and (end in ("today", "") or end >= (e.get("eff") or "")) and f["id"] not in {h["finding"] for h in hits}:
                    singles.append({"finding": f["id"], "live": f.get("live"), "period": f.get("period"), "arts": both,
                                    "amend": e.get("amend"), "eff": e.get("eff"), "status": e.get("status"), "text": t[:200]})
    print(f"second pass (any unapplied article deletion): {len(singles)} more findings cite from an article it should have removed")
    for h in singles:
        print(f"  HIT {h['finding']} live={h['live']} {h['period']} arts {h['arts']} <- {h['amend']} ({h['status']}): {h['text'][:120]}")
    hits += singles
    OUT.write_text(json.dumps({"leftovers": leftovers, "hits": hits}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{n_ranges} article-range deletions in the application logs; {len(leftovers)} left articles standing "
          f"in {len({r['law'] for r in leftovers})} laws; {len(hits)} findings rest on such an article")
    for r in leftovers:
        print(f"  {r['law']}: {r['amend']} ({r['eff']}, {r['status']}) '{r['range']}' left {r['left_standing'][:12]}")
    for h in hits:
        print(f"  HIT {h['finding']} live={h['live']} {h['period']} arts {h['arts']} <- {h['amend']} '{h.get('range') or h.get('text', '')[:80]}'")


if __name__ == "__main__":
    main()
