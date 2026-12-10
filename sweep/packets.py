"""Evidence packets for reviewing sweep candidates (tiers A and B).

  python -I -X utf8 sweep/packets.py [--size 40]

Writes sweep/review/batch_NN.json: each item carries the candidate and every
text a reviewer needs to judge it without the corpus: the citing paragraph,
the target article as in force that day, the amending instruction, the
instruction that removed the cited unit, the gazette titles of a cited issue.
"""
from __future__ import annotations

import json
import re
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ingest"))
CORPUS = ROOT / "sweep" / "corpus"
OUT = ROOT / "sweep" / "out"
REVIEW = ROOT / "sweep" / "review"
TODAY = "2026-12-03"
LAWS = {l["slug"]: l for l in json.loads((ROOT / "sweep" / "laws.json").read_text(encoding="utf-8"))["laws"]}


@lru_cache(maxsize=256)
def versions(slug: str) -> list[tuple[str, dict]]:
    return [(f.stem, json.loads(f.read_text(encoding="utf-8"))) for f in sorted((CORPUS / slug / "versions").glob("*.json"))]


@lru_cache(maxsize=256)
def log(slug: str) -> list[dict]:
    return json.loads((CORPUS / slug / "log.json").read_text(encoding="utf-8"))


def at(slug: str, date: str) -> tuple[str, dict]:
    vs = versions(slug)
    c = [x for x in vs if x[0] <= date]
    return c[-1] if c else vs[0]


def article(slug: str, date: str, num: str) -> list[str] | None:
    d, v = at(slug, date)
    a = next((x for x in v["articles"] if x["num"] == num), None)
    return a["paras"] if a else None


INDEX: dict = {}


def titles(issue: int, year: int) -> list[str]:
    if not INDEX:
        for line in (ROOT / "data" / "nn_index.jsonl").read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            y, i, _ = r["eli"].split("/")
            INDEX.setdefault((int(i), int(y)), []).append(r["title"])
    return INDEX.get((issue, year), [])


def packet(c: dict) -> dict:
    k = c["kind"]
    p = {"cid": c["cid"], "kind": k, "tier": c["tier"], "law": LAWS.get(c["act"], {}).get("title", c["act"]),
         "slug": c["act"], "notes": c.get("notes", [])}
    if k == "REF":
        m = re.match(r"članak (\S+)", c["why"])
        tart = m.group(1) if m else None
        p.update({"where": f"čl. {c['art']}" + (f" st. {c['st']}" if c["st"] else "") + (f" t. {c['to']}" if c["to"] else ""),
                  "reference": c["text"], "problem": c["why"], "status": c["status"], "scope": c["scope"],
                  "target_law": LAWS.get(c["target_act"], {}).get("title"), "dates": [c["from"], c["to_date"]],
                  "live": c["live"], "citing_paragraph": c.get("context") or c["para"],
                  "published_in": c.get("published_in"), "citing_text_since": c.get("citing_text_since"),
                  "unit_last_existed": c.get("unit_last_existed")})
        d_today, v_today = at(c["act"], TODAY)
        para = re.sub(r"\s+", " ", c["para"]).strip()
        p["version_in_force_today"] = d_today
        p["citing_text_in_force_today"] = any(para in re.sub(r"\s+", " ", q) for a in v_today["articles"] for q in a["paras"])
        if tart:
            p["target_article_then"] = article(c["target_act"], c["to_date"], tart)
            p["target_law_sources"] = [x["eli"] for x in json.loads((CORPUS / c["target_act"] / "sources.json").read_text(encoding="utf-8"))]
            p["target_article_change_log"] = [
                {"eff": r["eff"], "nn": r.get("amend"), "status": r["status"], "text": r["text"][:220]}
                for r in log(c["target_act"]) if str((r.get("loc") or [None])[0]) == tart][:25]
            last = c.get("unit_last_existed")
            if last:
                p["target_article_when_it_last_had_the_unit"] = article(c["target_act"], last, tart)
                nxt = [d for d, _ in versions(c["target_act"]) if d > last]
                if nxt:
                    p["instructions_that_changed_it"] = [
                        {"nn": r.get("amend"), "art": r.get("amend_art"), "text": r["text"], "status": r["status"]}
                        for r in log(c["target_act"]) if r["eff"] == nxt[0] and str((r.get("loc") or [None])[0]) == tart][:8]
    elif k == "F3":
        ev = c["evidence"]
        loc = ev.get("loc") or [None]
        p.update({"where": c["where"], "from": c["from"], "instruction": ev["instruction"], "status": ev["status"],
                  "why": ev.get("why"), "auto_triage": c.get("auto_triage"), "locator": loc})
        p["law_sources"] = [x["eli"] for x in json.loads((CORPUS / c["act"] / "sources.json").read_text(encoding="utf-8"))]
        p["target_in_published_acts"] = c.get("target_in_published_acts")
        if loc[0]:
            p["article_change_log"] = [
                {"eff": r["eff"], "nn": r.get("amend"), "status": r["status"], "text": r["text"][:220]}
                for r in log(c["act"]) if str((r.get("loc") or [None])[0]) == str(loc[0]) and r["eff"] <= c["from"]][:25]
            prev = [d for d, _ in versions(c["act"]) if d < c["from"]]
            if prev:
                p["article_before"] = article(c["act"], prev[-1], str(loc[0]))
    elif k == "CIT":
        ev = c["evidence"]
        p.update({"where": c["where"], "from": c.get("from"), "type": ev["type"], "cited": ev["cited"],
                  "context": ev["context"], "issues": ev.get("issues"), "cited_law": ev.get("law")})
        for iss in ev.get("issues", [])[:4]:
            a, b = iss.split("/")
            p.setdefault("issue_titles", {})[iss] = titles(int(a), int(b))[:40]
        law = LAWS.get(ev.get("law") or "", None)
        if law:
            p["cited_law_publications"] = [law["base"]] + law["amendments"] + law["pt"] + law["corrections"]
    elif k == "STALE":
        ev = c["evidence"]
        p.update({"where": c["where"], "type": ev["type"], "context": ev["context"], "cited_law": ev["law_title"],
                  "cited_law_base": LAWS[ev["law"]]["base"], "successor": ev["successor"],
                  "successor_title": next((l["title"] for l in LAWS.values() if l["base"] == ev["successor"]), None)})
    else:
        p.update({"where": c.get("where"), "from": c.get("from"), "to": c.get("to"), "live": c.get("live"),
                  "evidence": c.get("evidence"), "auto_triage": c.get("auto_triage")})
    return p


def main() -> None:
    args = sys.argv[1:]
    size = int(args[args.index("--size") + 1]) if "--size" in args else 40
    cands = json.loads((OUT / "candidates.json").read_text(encoding="utf-8"))
    sel = [c for c in cands if c["tier"] in ("A", "B")]
    order = {"A": 0, "B": 1}
    sel.sort(key=lambda c: (order[c["tier"]], c["kind"], c["act"]))
    REVIEW.mkdir(parents=True, exist_ok=True)
    for f in REVIEW.glob("batch_*.json"):
        f.unlink()
    n = 0
    for i in range(0, len(sel), size):
        (REVIEW / f"batch_{i // size + 1:03d}.json").write_text(
            json.dumps([packet(c) for c in sel[i:i + size]], ensure_ascii=False, indent=1), encoding="utf-8")
        n += 1
    print(f"{len(sel)} candidates in {n} batches -> sweep/review/")


if __name__ == "__main__":
    main()
