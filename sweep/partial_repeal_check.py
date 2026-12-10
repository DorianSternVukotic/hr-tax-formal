"""Partial repeals made by OTHER laws, checked against the findings.

  python -I -X utf8 sweep/partial_repeal_check.py

A law can end single provisions of another law in its final provisions
("Dana 1. ožujka 2024. prestaju važiti … 4. članak 19. stavak 6. Zakona o
Poreznoj upravi").  The consolidator applies only the acts of a law's own
family, so such repeals are missed, and a finding can rest on a provision that
no longer stands (the citing unit, or the unit whose existence makes the
fault).  Every cached act of every catalogued law is scanned for a repeal
clause; inside it, each mention of a law with findings is matched to the
articles named just before it.  Writes sweep/out/partial_repeal_check.json.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "ingest"), str(ROOT / "sweep"), str(ROOT / "audit")]
import nn  # noqa: E402
import parse  # noqa: E402
from build_all import law_rx  # noqa: E402

OUT = ROOT / "sweep" / "out" / "partial_repeal_check.json"
REPEAL = re.compile(r"prestaj\w*\s+(?:s[ue]\s+)?(?:važiti|primjenjivati)|stavlja\w*\s+se\s+izvan\s+snage", re.I)
ART = re.compile(r"(?:čl\.|član\w*)\s+((?:\d+\.?(?:[a-z](?![a-zčćšžđ]))?\.?(?:\s*(?:stav\w*|točk\w*|podstav\w*)\s*[\d.,\si–-]+)?[\s,i–-]*(?:do|–|-)?\s*)+)", re.I)


def cached_blocks(eli: str):
    url = nn.eli_url(eli) + "/hrv/html"
    if not nn._cache_path(url, ".html").exists():
        return None
    try:
        return parse.blocks(nn.html(eli))
    except Exception:
        return None


def art_numbers(clause: str) -> set[str]:
    out = set()
    for m in ART.finditer(clause):
        span = m.group(1)
        # article numbers are the numbers right after 'članak/članci/čl.' or in a list/range of them,
        # before any 'stavak/točka'
        head = re.split(r"stav\w*|točk\w*|podstav\w*", span, maxsplit=1)[0]
        nums = re.findall(r"(\d+)\.?(?:([a-z])(?![a-zčćšžđ]))?", head)
        vals = [n + (("." + l) if l else "") for n, l in nums]
        rng = re.search(r"(\d+)\.?\s*(?:do|–|-)\s*(\d+)\.", head)
        if rng and int(rng.group(2)) - int(rng.group(1)) < 200:
            vals += [str(k) for k in range(int(rng.group(1)), int(rng.group(2)) + 1)]
        out |= set(vals)
    return out


def main() -> None:
    laws = json.loads((ROOT / "sweep" / "laws.json").read_text(encoding="utf-8"))["laws"]
    by_slug = {l["slug"]: l for l in laws}
    findings = json.loads((ROOT / "sweep" / "findings.json").read_text(encoding="utf-8"))
    cands = {c["cid"]: c for c in json.loads((ROOT / "sweep" / "out" / "candidates.json").read_text(encoding="utf-8"))}
    flaws: dict = {}
    for f in findings:
        if f["act"] in by_slug:
            flaws.setdefault(f["act"], []).append(f)
    rxs = {s: law_rx(by_slug[s]) for s in flaws}
    acts = sorted({e for l in laws for e in [l["base"]] + l["amendments"] + l["pt"] + l.get("corrections", [])})
    hits, scanned, clauses = [], 0, 0
    for k, eli in enumerate(acts):
        bl = cached_blocks(eli)
        if bl is None:
            continue
        scanned += 1
        texts = [t for kind, t in bl if kind != "table"]
        window = 0
        for i, t in enumerate(texts):
            if REPEAL.search(t):
                window = 40
            elif re.match(r"^\s*Članak\s+\d", t):
                window = 0
            if window <= 0:
                continue
            window -= 1
            for slug, rx in rxs.items():
                fam = set([by_slug[slug]["base"]] + by_slug[slug]["amendments"])
                if eli in fam:
                    continue
                for m in rx.finditer(t):
                    start = max(t.rfind(";", 0, m.start()), t.rfind("Zakona", 0, m.start() - 1), -1)
                    clause = t[start + 1:m.end()] if start >= 0 else t[max(0, m.start() - 250):m.end()]
                    named = art_numbers(clause)
                    if not named:
                        continue
                    clauses += 1
                    for f in flaws[slug]:
                        c = cands.get(f.get("cid") or "", {})
                        arts = {c["art"]} if c.get("art") else set()
                        for key in ("where", "summary"):
                            for a in re.findall(r"(?:čl\.|[Aa]rticles?|[Aa]rt\.|članak|članka)\s*(\d+\.?[a-z]?)",
                                                f.get(key) or ""):
                                arts.add(a.rstrip(".").replace(" ", ""))
                        both = sorted(a for a in arts if a in named or a.replace(".", "") in {n.replace(".", "") for n in named})
                        if both:
                            hits.append({"finding": f["id"], "law": slug, "live": f.get("live"), "arts": both,
                                         "act": eli, "clause": clause[-400:], "context": texts[max(0, i - 3):i + 1][-1][:300]})
        if k % 2000 == 0:
            print(f"{k}/{len(acts)} acts", flush=True)
    seen, uniq = set(), []
    for h in hits:
        key = (h["finding"], h["act"])
        if key not in seen:
            seen.add(key)
            uniq.append(h)
    OUT.write_text(json.dumps(uniq, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{scanned} cached acts scanned; {clauses} repeal clauses naming a law with findings; {len(uniq)} finding/act pairs")
    for h in uniq:
        print(f"  {h['finding']} ({h['law']}, live={h['live']}) arts {h['arts']} in {h['act']}: …{h['clause'][-160:]}")


if __name__ == "__main__":
    main()
