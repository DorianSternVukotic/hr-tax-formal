"""Match the two independent pilot tracks (A*, B*) finding by finding.

Two findings match when they concern the same bylaw and their bylaw articles
overlap, and either the category is the same or the law articles overlap or
the quotes share most of their words.  Greedy best-first matching.

Output: hier/review/reconciled.json (one row per distinct finding: both
tracks, or one), and counts per bylaw.  Usage: python -I -X utf8 hier/review/reconcile.py
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "pilot_out"
CONF = {"sigurno": 3, "argument": 2, "pitanje": 1}


def arts(s: str | None) -> set[str]:
    return {re.sub(r"\s+", "", m).lower() for m in re.findall(r"čl\.\s*(\d+\.?\s?[a-z]?)", s or "")}


def words(s: str | None) -> set[str]:
    return {w[:6] for w in re.findall(r"[a-zčćđšž]{4,}", (s or "").lower())}


def load(track: str) -> list[dict]:
    out = []
    for f in sorted(OUT.glob(f"{track}*.json")):
        for x in json.loads(f.read_text(encoding="utf-8")):
            if x.get("category") == "none":
                continue
            x["_track"], x["_file"] = track, f.name
            out.append(x)
    return out


def score(a: dict, b: dict) -> float:
    if a["bylaw"] != b["bylaw"]:
        return 0.0
    ba, bb = arts(a.get("bylaw_provision")), arts(b.get("bylaw_provision"))
    if not (ba & bb):
        return 0.0
    s = 1.0
    if a.get("category") == b.get("category"):
        s += 1.0
    if arts(a.get("law_provision")) & arts(b.get("law_provision")):
        s += 1.0
    qa, qb = words(a.get("bylaw_quote")), words(b.get("bylaw_quote"))
    if qa and qb:
        s += len(qa & qb) / len(qa | qb)
    ea, eb = words(a.get("explanation")), words(b.get("explanation"))
    if ea and eb:
        s += len(ea & eb) / len(ea | eb)
    return s


def main() -> None:
    A, B = load("A"), load("B")
    covered = {x["bylaw"] for x in B}
    A_cov = [x for x in A if x["bylaw"] in covered]   # compare only bylaws that both tracks finished
    pairs = sorted(((score(a, b), i, j) for i, a in enumerate(A_cov) for j, b in enumerate(B)), reverse=True)
    used_a, used_b, rows = set(), set(), []
    for s, i, j in pairs:
        if s < 2.0:
            break
        if i in used_a or j in used_b:
            continue
        used_a.add(i)
        used_b.add(j)
        rows.append({"bylaw": A_cov[i]["bylaw"], "agree": True, "score": round(s, 2), "a": A_cov[i], "b": B[j]})
    rows += [{"bylaw": a["bylaw"], "agree": False, "a": a, "b": None} for i, a in enumerate(A_cov) if i not in used_a]
    rows += [{"bylaw": b["bylaw"], "agree": False, "a": None, "b": b} for j, b in enumerate(B) if j not in used_b]
    for r in rows:
        xs = [x for x in (r["a"], r["b"]) if x]
        r["max_conf"] = max(CONF.get(x.get("confidence"), 0) for x in xs)
        r["severity"] = max((x.get("severity") or "low" for x in xs), key=lambda s: ["low", "medium", "high"].index(s)
                            if s in ("low", "medium", "high") else 0)
    rows.sort(key=lambda r: (r["bylaw"], not r["agree"]))
    (HERE / "reconciled.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    per = defaultdict(Counter)
    for r in rows:
        per[r["bylaw"]]["both" if r["agree"] else ("A only" if r["a"] else "B only")] += 1
    tot = Counter()
    for b, c in sorted(per.items()):
        tot.update(c)
        print(f"{b:14} both {c['both']:2}  A only {c['A only']:2}  B only {c['B only']:2}")
    print("total", dict(tot), "| bylaws compared:", len(per))
    hi = Counter((r["agree"], r["max_conf"]) for r in rows)
    print("agreement by max confidence (agree, conf):", dict(sorted(hi.items())))


if __name__ == "__main__":
    main()
