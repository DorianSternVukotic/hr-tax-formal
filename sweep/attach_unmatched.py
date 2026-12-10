"""Attach amendments whose title names no catalogued law (renamed laws,
misspelt titles, "(regionalne)" etc.) to the law their first instruction
cites by NN issues: "U Zakonu o X (»Narodne novine«, br. 10/97, 107/07)".

A candidate law must have its base act or a pročišćeni tekst in the first
cited issue, and every other cited issue must hold one of its acts (base,
pročišćeni tekst, amendment, correction) or be later than all of them.
Exactly one candidate must remain, published before the amendment.

Writes the attachments into sweep/laws.json (backup: laws.json.bak, kept
from the first run) and the report to hier/out/attached_amendments.json.

Usage: NN_OFFLINE=1 python -I -X utf8 sweep/attach_unmatched.py [--dry]
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "ingest"), str(ROOT / "hier")]
import nn  # noqa: E402
import parse  # noqa: E402
from bylaw_catalog import NNREF, nn_issues, stem_set  # noqa: E402

LAWS = ROOT / "sweep" / "laws.json"
FIRST = re.compile(r"(?:U\s+)?(?:Ustavn\w+\s+)?(?:Zakon\w*|Carinsk\w+\s+zakon\w*|Stečajn\w+\s+zakon\w*|\w+\s+zakon\w*)\s+(?:[^()]|\((?:EZ|EU|EEZ|EK|regionaln\w*|SE)\))+?" + NNREF, re.S)


def key(e: str) -> tuple[int, int, int]:
    return tuple(int(x) for x in e.split("/"))  # type: ignore[return-value]


def main(dry: bool) -> None:
    data = json.loads(LAWS.read_text(encoding="utf-8"))
    laws = data["laws"]
    by_issue: dict[tuple[int, int], list[dict]] = {}
    for l in laws:
        for e in [l["base"]] + l["pt"] + l["amendments"] + l.get("corrections", []):
            y, i, _ = key(e)
            by_issue.setdefault((y, i), []).append(l)
    rep, still = [], []
    for u in data["unmatched"]:
        e = u["eli"]
        try:
            h = nn.html(e)
        except FileNotFoundError:
            still.append({**u, "why": "not cached"})
            continue
        am = parse.parse_amending(h, e)
        text = " ".join(it["text"] for a in am["articles"][:2] for it in a["items"][:2])
        if not text:
            act = parse.parse_act(h, e)
            text = " ".join(p for a in act["articles"][:2] for p in a["paras"][:2])
        m = FIRST.search(text[:1500])
        if not m:
            still.append({**u, "why": "no NN citation in the first instruction", "first": text[:200]})
            continue
        iss = nn_issues(m.group("nn"))
        if not iss:
            still.append({**u, "why": "citation without issues", "first": text[:200]})
            continue
        cands = []
        for l in {id(x): x for x in by_issue.get(iss[0], [])}.values():
            heads = {key(x)[:2] for x in [l["base"]] + l["pt"]}
            if iss[0] not in heads or key(l["base"]) >= key(e):
                continue
            own = {key(x)[:2] for x in [l["base"]] + l["pt"] + l["amendments"] + l.get("corrections", [])}
            last = max(own)
            miss = [i for i in iss if i not in own and i <= last]
            name = stem_set(m.group(0)[:m.start("nn") - m.start()])
            sim = len(name & stem_set(l["title"])) / max(1, len(name | stem_set(l["title"])))
            if len(miss) <= max(0, len(iss) // 5) and sim >= 0.3:   # tolerate a stray misprint in a long list
                cands.append((len(miss) - sim, l))
        cands.sort(key=lambda x: x[0])
        if not cands or (len(cands) > 1 and cands[1][0] - cands[0][0] < 0.15):
            still.append({**u, "why": f"{len(cands)} candidate laws", "first": text[:200],
                          "candidates": [c[1]["slug"] for c in cands[:4]]})
            continue
        l = cands[0][1]
        rep.append({"eli": e, "title": u["title"], "law": l["slug"], "law_title": l["title"], "in_force": l["in_force"],
                    "cited": m.group(0)[:300], "missing_issues": cands[0][0]})
        if not dry and e not in l["amendments"]:
            l["amendments"] = sorted(l["amendments"] + [e], key=key)
            l.setdefault("attached_by_citation", []).append(e)
    if not dry:
        bak = LAWS.with_suffix(".json.bak")
        if not bak.exists():
            shutil.copy2(LAWS, bak)
        att = {r["eli"] for r in rep}
        data["unmatched"] = [u for u in data["unmatched"] if u["eli"] not in att]
        LAWS.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    out = ROOT / "hier" / "out" / "attached_amendments.json"
    out.write_text(json.dumps({"attached": rep, "unresolved": still}, ensure_ascii=False, indent=1), encoding="utf-8")
    live = sorted({r["law"] for r in rep if r["in_force"]})
    print(len(rep), "attached;", len(still), "unresolved;", len(live), "laws in force affected")
    for r in rep:
        if r["in_force"]:
            print(" ", r["eli"], "->", r["law"], "|", r["title"][:70])
    print("in-force laws to rebuild:", " ".join(live))


if __name__ == "__main__":
    main("--dry" in sys.argv)
