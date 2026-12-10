"""Rank the sweep's detector hits and run automatic checks on each.

  python -I -X utf8 sweep/triage.py

Reads sweep/out/{refs,detect}.json; writes sweep/out/candidates.json and
prints counts per tier.

Automatic checks
* REF  published: the reference (and the words around it) appears verbatim in
       an act of the citing law as published in NN (base text or an amendment),
       so it is not an artefact of our consolidation;
       history: when the target unit last existed (never / removed on date D);
       intro: when the citing text first appeared in the consolidated law.
* F3   whether the quoted target text is missing from the whole article, the
       whole act, or only from the stated unit (wrong locator).
Tiers
  A  live; detector is precise for this kind; automatic checks passed
  B  live but needs reading (medium confidence, or kinds with judgement), or
     historical with checks passed
  C  probable artefact of parsing/consolidation (uncertain, unpublished text,
     parser limitations) — counted, not reviewed one by one
"""
from __future__ import annotations

import json
import re
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ingest"))
sys.path.insert(0, str(ROOT / "audit"))
import nn  # noqa: E402
import parse  # noqa: E402

CORPUS = ROOT / "sweep" / "corpus"
OUT = ROOT / "sweep" / "out"


def norm(s: str) -> str:
    s = s.replace("\xa0", " ").replace("„", "»").replace("“", "«").replace("”", "«")
    return re.sub(r"\s+", " ", s).strip().lower()


@lru_cache(maxsize=4096)
def act_text(eli: str) -> str:
    try:
        return norm(" ".join(t for _, t in parse.blocks(nn.html(eli))))
    except Exception:
        return ""


@lru_cache(maxsize=2048)
def sources(slug: str) -> list[dict]:
    return json.loads((CORPUS / slug / "sources.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=256)
def versions(slug: str) -> list[tuple[str, dict]]:
    return [(f.stem, json.loads(f.read_text(encoding="utf-8"))) for f in sorted((CORPUS / slug / "versions").glob("*.json"))]


def published_in(slug: str, para: str, ref_text: str) -> str | None:
    """ELI of the published act (of this law) whose text contains the
    reference together with some words around it."""
    p = norm(re.sub(r"^\(\d+[a-z]?\)\s*", "", para))
    r = norm(ref_text)
    i = p.find(r)
    if i < 0:
        return None
    lo, hi = max(0, i - 40), min(len(p), i + len(r) + 40)
    win = p[lo:hi]
    # trim to word boundaries so a mid-word cut does not spoil the match
    win = win[win.find(" ") + 1 if lo > 0 else 0:]
    win = win[:win.rfind(" ")] if hi < len(p) else win
    for s in sources(slug):
        if win and win in act_text(s["eli"]):
            return s["eli"]
    # text assembled from the base and an amendment is never verbatim in one act:
    # accept the bare reference in an act of the law, marked as weaker
    for s in sources(slug):
        if re.search(r"(?<![\w.])" + re.escape(r) + r"(?![\w])", act_text(s["eli"])):
            return s["eli"] + " (reference only)"
    return None


def first_seen(slug: str, art: str, para: str) -> str | None:
    p = norm(para)
    for d, v in versions(slug):
        for a in v["articles"]:
            if a["num"] == art and any(p in norm(x) for x in a["paras"]):
                return d
    return None


def unit_history(target: str, why: str, art_cited: str | None) -> dict:
    """When the cited article / stavak last existed in the target act."""
    import refs as R
    R.CORPUS = CORPUS
    m = re.match(r"članak (\S+) (?:has no stavak (\S+)|does not exist|is deleted|has no točka (\S+)|st\. (\S+) has no točka (\S+))", why)
    if not m:
        return {}
    art = m.group(1)
    st = m.group(2) or m.group(4)
    to = m.group(3) or m.group(5)

    def has_point(paras: list[str], t: str) -> bool:
        return any(re.match(rf"^{re.escape(t)}[.)]\s", p) for p in paras)

    last_ok = None
    for d, v in versions(target):
        a = next((x for x in v["articles"] if x["num"] == art), None)
        ok = a is not None and a["paras"] != ["Brisan."]
        if ok and st:
            ok = any(re.match(rf"^\({re.escape(st)}\)\s", p) for p in a["paras"])
        if ok and to:
            paras = a["paras"]
            if st:
                i = next(i for i, p in enumerate(paras) if re.match(rf"^\({re.escape(st)}\)\s", p))
                j = next((k for k in range(i + 1, len(paras)) if re.match(r"^\(\d+[a-z]?\)\s", paras[k])), len(paras))
                paras = paras[i:j]
            ok = has_point(paras, to)
        if ok:
            last_ok = d
    return {"unit_last_existed": last_ok}


LAWS = {l["slug"]: l for l in json.loads((ROOT / "sweep" / "laws.json").read_text(encoding="utf-8"))["laws"]}


def other_law(g: dict) -> bool:
    """'članka 171. Zakona o socijalnoj zaštiti (»Narodne novine«, br. 28/83)':
    the cited issues belong to none of the target law's acts."""
    ctx = g.get("context") or g["para"]
    i = ctx.find(g["text"])
    if i < 0:
        return False
    m = re.match(r"[^()]{0,120}?\(\s*[»\"“]?\s*Narodne\s+novine\s*[«\"”]?,?\s*(?:br\.|broj)\s*([^)]*)\)",
                 ctx[i + len(g["text"]):i + len(g["text"]) + 250])
    if not m:
        return False
    l = LAWS.get(g["target_act"])
    if not l:
        return False
    fam = {(int(e.split("/")[1]), int(e.split("/")[0])) for e in [l["base"]] + l["amendments"] + l["pt"] + l["corrections"]}
    nums = set()
    for a, b in re.findall(r"(\d+)\s*/\s*(\d{2,4})", m.group(1)):
        b = int(b)
        nums.add((int(a), b if b > 1900 else (1900 + b if b > 50 else 2000 + b)))
    return bool(nums) and not (nums & fam)


def tier_ref(g: dict) -> tuple[str, list[str]]:
    notes = []
    if g["uncertain"]:
        return "C", ["target article touched by an instruction we could not apply"]
    if g.get("scope") == "ext" and other_law(g):
        return "C", ["the citation after the law's name is of an older law of the same name"]
    pub = published_in(g["act"], g.get("context") or g["para"], g["text"])
    g["published_in"] = pub
    if not pub:
        return "C", ["reference not found verbatim in any published act of the law"]
    g.update(unit_history(g["target_act"], g["why"], None))
    g["citing_text_since"] = first_seen(g["act"], g["art"], g.get("context") or g["para"])
    if g["status"] == "misplaced":
        if re.search(r"stav(?:cima|aka|ci|ke)\b|stavk\w*\s+\d+\.\s*(?:,|i)\s*\d", g["text"], re.I):
            return "C", ["točke cited after a list of stavci: our parser cannot tell which stavak they belong to"]
        notes.append("wrong level word (stavak/točka)")
    if g["live"] and g["confidence"] == "high":
        return "A", notes
    return "B", notes


def tier_det(d: dict) -> tuple[str, list[str]]:
    k = d["kind"]
    ev = d.get("evidence") if isinstance(d.get("evidence"), dict) else {}
    if k == "F3":
        if ev.get("status") == "unparsed" or ev.get("cascade_risk"):
            return "C", ["not parsed or follows an earlier failure on the same article"]
        if ev.get("status") == "repaired":
            return "B", ["repaired by a known-fault rule"]
        tri = d.get("auto_triage", "")
        m = re.search(r"target not found in čl\. \S+ \[.*?\]: (.+)$", ev.get("why") or "")
        if m:
            # the quoted text must not be in any act of the law published before the amendment
            needle = norm(m.group(1))
            amend = ev.get("amend")
            k = tuple(map(int, amend.split("/"))) if amend else (9999,)
            seen = [s["eli"] for s in sources(d["act"]) if s["eli"] != amend
                    and tuple(map(int, s["eli"].split("/"))) < k and needle in act_text(s["eli"])]
            d["target_in_published_acts"] = seen
            if seen:
                return "B", [f"quoted text appears in published act(s) {', '.join(seen[:3])}: consolidation may have lost it"]
            if "absent from the article" in tri:
                return "A", ["quoted text is in no act of the law published before the amendment"]
        if "absent from the article" in tri:
            return "A", []
        return "B", [tri]
    if k == "CIT":
        t = ev.get("type")
        if t == "nonexistent-issue":
            return "A", []
        return "B", []
    if k in ("F4", "F5", "META"):
        return ("B" if d.get("live") is not False else "C"), []
    return "C", []


def main() -> None:
    refs = json.loads((OUT / "refs.json").read_text(encoding="utf-8"))
    det = json.loads((OUT / "detect.json").read_text(encoding="utf-8"))
    cands = []
    for g in refs:
        t, notes = tier_ref(g)
        cands.append({"kind": "REF", "tier": t, "notes": notes, **g})
    for d in det:
        if d["kind"] in ("KUNA", "ERROR"):
            continue
        t, notes = tier_det(d)
        cands.append({"tier": t, "notes": notes, **d})
    import hashlib
    for c in cands:
        # stable id: the same finding keeps its id across re-runs (dates and checks excluded)
        if c["kind"] == "REF":
            key = [c["kind"], c["act"], c["art"], c.get("st"), c.get("to"), c["text"], c["target_act"], c["why"]]
        else:
            ev = {k: v for k, v in (c.get("evidence") or {}).items() if k not in ("cascade_risk",)} if isinstance(c.get("evidence"), dict) else c.get("evidence")
            key = [c["kind"], c["act"], c.get("where"), json.dumps(ev, ensure_ascii=False, sort_keys=True)]
        c["cid"] = "C" + hashlib.sha1(json.dumps(key, ensure_ascii=False).encode("utf-8")).hexdigest()[:8]
    # a detector can report the same thing twice (e.g. two identical sentences): keep one
    seen: set[str] = set()
    cands = [c for c in cands if not (c["cid"] in seen or seen.add(c["cid"]))]
    (OUT / "candidates.json").write_text(json.dumps(cands, ensure_ascii=False, indent=0), encoding="utf-8")
    summ: dict = {}
    for c in cands:
        sub = c.get("status") if c["kind"] == "REF" else (c.get("evidence", {}) or {}).get("type") or c.get("auto_triage", "")[:40]
        k = (c["tier"], c["kind"], str(sub))
        summ[k] = summ.get(k, 0) + 1
    for k in sorted(summ):
        print(f"{summ[k]:6}  {' '.join(k)}")


if __name__ == "__main__":
    main()
