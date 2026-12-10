"""Second-stage check of 'issue-without-act-of-law' citations.

A gazette citation of law L lists issue N/YY, but no act in that issue has L's
name in its title.  Laws are sometimes amended from inside another law (its
transitional or final provisions), and those issues legitimately belong in the
list.  This script reads the text of every act of type Zakon/Uredba/Odluka in
the cited issue and keeps the candidate only if none of them names L.

  python -I -X utf8 sweep/cit_verify.py [--fetch]

Writes sweep/out/cit_verified.json.  Without --fetch only cached acts are read
(a candidate with unread acts is marked 'unchecked').
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ingest"))
sys.path.insert(0, str(ROOT / "sweep"))
import nn  # noqa: E402
import parse  # noqa: E402
from build_all import law_rx  # noqa: E402

OUT = ROOT / "sweep" / "out"
LAWS = {l["slug"]: l for l in json.loads((ROOT / "sweep" / "laws.json").read_text(encoding="utf-8"))["laws"]}


def index() -> dict:
    by: dict = {}
    for line in (ROOT / "data" / "nn_index.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        y, i, _ = r["eli"].split("/")
        by.setdefault((int(i), int(y)), []).append(r)
    return by


import unicodedata


def fold(s: str) -> list[str]:
    s = unicodedata.normalize("NFKD", s.lower().replace("đ", "d"))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return re.findall(r"[a-z0-9]+", s)


def stems(name: str) -> list[str]:
    ws = [w for w in fold(name) if w not in ("o",)]
    return [w[:max(3, min(len(w) - 2, 6))] for w in ws]


def mentions(text: str, names: list[list[str]]) -> bool:
    """Some name's word stems occur as a contiguous run of words (inflection,
    š/s and -og/-oga spelling tolerated)."""
    toks = fold(text)
    for st in names:
        n = len(st)
        if not n:
            continue
        for i in range(len(toks) - n + 1):
            if all(toks[i + j].startswith(st[j]) for j in range(n)):
                return True
    return False


def names_of(law: dict, idx: dict) -> list[list[str]]:
    """The law's name now and as its own amending acts named it."""
    out = [stems(law["key"])]
    for e in [law["base"]] + law["amendments"] + law["pt"]:
        y, i, _ = e.split("/")
        for r in idx.get((int(i), int(y)), []):
            if r["eli"] == e:
                m = re.search(r"\b(?:Zakona?|Zakonika?)\s+(o\s+.+)$", r["title"])
                if m:
                    out.append(stems(m.group(1)))
    uniq = []
    for x in out:
        if x not in uniq:
            uniq.append(x)
    return uniq


def text_of(eli: str, fetch: bool) -> str | None:
    if not fetch and not nn._cache_path(nn.eli_url(eli) + "/hrv/html", ".html").exists():
        return None
    try:
        return " ".join(t for _, t in parse.blocks(nn.html(eli)))
    except Exception:
        return None


def main(fetch: bool) -> None:
    det = json.loads((OUT / "detect.json").read_text(encoding="utf-8"))
    idx = index()
    cands = [d for d in det if d["kind"] == "CIT" and d["evidence"]["type"] == "issue-without-act-of-law"]
    out = []
    for d in cands:
        law = LAWS.get(d["evidence"]["law"])
        if not law:
            continue
        names = names_of(law, idx)
        for iss in d["evidence"]["issues"]:
            a, y = (int(x) for x in iss.split("/"))
            acts = [r for r in idx.get((a, y), []) if re.match(r"^(?:Zakon|Kazneni|Obiteljski|Opći|Pomorski|Ustavni|Uredba|Odluka\s+Ustavnog|Odluka\s+o\s+proglašenju|Ukaz|Vjerodostojno|Ispravak|Rješenje\s+Ustavnog)", r["title"])]
            mention, unread = [], []
            if any(mentions(r["title"], names) for r in idx.get((a, y), [])):
                mention.append("title")
            for r in ([] if mention else acts):
                t = text_of(r["eli"], fetch)
                if t is None:
                    unread.append(r["eli"])
                elif mentions(t, names):
                    mention.append(r["eli"])
            out.append({"act": d["act"], "where": d["where"], "from": d.get("from"), "live": d.get("live"),
                        "law": law["slug"], "law_title": law["title"], "issue": iss, "cited": d["evidence"]["cited"],
                        "context": d["evidence"]["context"], "acts_in_issue": len(idx.get((a, y), [])),
                        "laws_in_issue": [r["eli"] for r in acts], "mentioned_in": mention, "unread": unread,
                        "verdict": "accounted" if mention else ("unchecked" if unread else "no-act-names-the-law")})
    (OUT / "cit_verified.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    c: dict = {}
    for o in out:
        c[o["verdict"]] = c.get(o["verdict"], 0) + 1
    print(c)


if __name__ == "__main__":
    if "--interval" in sys.argv:
        nn._MIN_INTERVAL = float(sys.argv[sys.argv.index("--interval") + 1])
    main("--fetch" in sys.argv)
