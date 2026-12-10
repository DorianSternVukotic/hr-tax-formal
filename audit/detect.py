"""Drafting-fault detectors over the consolidated corpus (F3-F7, metadata,
gazette citations). Reference faults (F1) come from refs.py.

Writes audit/out/detect.json: a list of candidate findings, each with
{id, kind, act, where, from, to, live, evidence, auto_triage}.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ingest"))
from consolidate import Q, ST_RE, TO_RE, nnum  # noqa: E402
from build import genitive_title  # noqa: E402

CORPUS = ROOT / "corpus"
OUT = ROOT / "audit" / "out"
SLUGS = ["zpd", "doprinosi", "opz", "zlp", "pravilnik-pd"]
EURO_DAY = "2023-01-01"
PRIREZ_END = "2024-01-01"


def versions(slug):
    for f in sorted((CORPUS / slug / "versions").glob("*.json")):
        yield f.stem, json.loads(f.read_text(encoding="utf-8"))


def latest(slug):
    return list(versions(slug))[-1][0]


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("\xa0", " ")).strip().lower()


# ------------------------------------------------------------------ F3
def f3(slug: str) -> list[dict]:
    log = json.loads((CORPUS / slug / "log.json").read_text(encoding="utf-8"))
    vers = {d: v for d, v in versions(slug)}
    out = []
    for r in log:
        if r["status"] not in ("failed", "unparsed", "repaired", "widened"):
            continue
        tri = ""
        if r["status"] == "repaired":
            tri = "verified: " + r["repair"]["fault"]
        elif r["status"] == "failed" and "not found" in r.get("why", ""):
            m = re.search(r": (.*)$", r["why"])
            needle = norm(m.group(1)) if m else ""
            before = [v for d, v in vers.items() if d < r["eff"]]
            v = before[-1] if before else None
            art = (r.get("loc") or [None])[0]
            hay = ""
            if v and art:
                hay = " ".join(norm(" ".join(a["paras"]) + " " + a.get("heading", "")) for a in v["articles"] if a["num"] == str(art))
            if needle and needle in hay:
                tri = "target present elsewhere in the article (locator mismatch?)"
            elif needle and re.sub(r"\W", "", needle) in re.sub(r"\W", "", hay):
                tri = "target present up to spacing/punctuation"
            else:
                tri = "target absent from the article"
        elif r["status"] == "widened":
            tri = "target found outside the stated unit (wrong locator in the instruction?)"
        else:
            tri = "not parsed by the consolidator (unverified)"
        out.append({"kind": "F3", "act": slug, "where": f"NN {r['amend']} čl. {r['amend_art']}",
                    "from": r["eff"], "to": None, "live": None, "evidence": {"instruction": r["text"], "status": r["status"],
                                                                         "why": r.get("why", "")}, "auto_triage": tri})
    return out


# ------------------------------------------------------------------ F4
def f4(slug: str) -> list[dict]:
    hits: dict = {}
    last = latest(slug)
    for d, v in versions(slug):
        nums = [a["num"] for a in v["articles"]]
        for n in sorted(set(x for x in nums if nums.count(x) > 1)):
            hits.setdefault(("dup-article", n, ""), []).append(d)
        for a in v["articles"]:
            labels = [nnum(ST_RE.match(p).group(1)) for p in a["paras"] if ST_RE.match(p)]
            for n in sorted(set(x for x in labels if labels.count(x) > 1)):
                hits.setdefault(("dup-stavak", a["num"], n), []).append(d)
            if labels:
                ints = [int(re.sub(r"\D", "", x)) for x in labels if re.fullmatch(r"\d+", x)]
                exp = list(range(1, len(ints) + 1))
                if ints and ints != sorted(ints):
                    hits.setdefault(("stavak-order", a["num"], ",".join(labels)), []).append(d)
            # points inside each stavak
            cur, pts = "", {}
            for p in a["paras"]:
                m = ST_RE.match(p)
                if m:
                    cur = nnum(m.group(1))
                    continue
                m = TO_RE.match(p)
                if m:
                    pts.setdefault(cur, []).append(nnum(m.group(1)))
            for st, ls in pts.items():
                for n in sorted(set(x for x in ls if ls.count(x) > 1)):
                    hits.setdefault(("dup-tocka", a["num"], f"st{st or '-'} t{n}"), []).append(d)
    out = []
    for (k, art, det), ds in hits.items():
        out.append({"kind": "F4", "act": slug, "where": f"čl. {art} {det}".strip(), "from": ds[0], "to": ds[-1],
                    "live": ds[-1] == last, "evidence": {"type": k}, "auto_triage": ""})
    return out


# ------------------------------------------------------------------ F5
def f5(slug: str) -> list[dict]:
    hits: dict = {}
    last = latest(slug)
    for d, v in versions(slug):
        for a in v["articles"]:
            for i, p in enumerate(a["paras"]):
                if p.startswith("[TABLE]"):
                    continue
                t = re.sub(r"^(\(\d+[a-z]?\)|[a-zčćđšž]\)|\d+\))\s", "", p)
                t = re.sub(r"(?<![\w(.])[a-zčćđšž]\)", "", t)  # 'točke a)' style labels inside text
                op, cl = t.count("("), t.count(")")
                if op != cl:
                    hits.setdefault(("paren", a["num"], p[:160]), []).append(d)
                if t.count("»") != t.count("«") or t.count("„") != t.count("“"):
                    hits.setdefault(("quote", a["num"], p[:160]), []).append(d)
                m = re.match(r"^(\d+)\)\s", p)
                if m and not re.search(r"\b[a-zčćđšž]\)", " ".join(a["paras"])):
                    hits.setdefault(("label", a["num"], p[:80]), []).append(d)
    out = []
    for (k, art, txt), ds in hits.items():
        out.append({"kind": "F5", "act": slug, "where": f"čl. {art}", "from": ds[0], "to": ds[-1], "live": ds[-1] == last,
                    "evidence": {"type": k, "text": txt}, "auto_triage": ""})
    # unclosed quotations in the amending acts as published
    src = json.loads((CORPUS / slug / "sources.json").read_text(encoding="utf-8"))
    for s in src:
        for w in s.get("parse_warnings", []) or []:
            mid = w.get("type") == "reopened_quote"
            out.append({"kind": "F5", "act": slug, "where": f"NN {s['eli']} čl. {w.get('article')}", "from": s.get("in_force"),
                        "to": None, "live": None,
                        "evidence": {"type": "quote-closed-mid-insertion" if mid else "unclosed-quote-in-amending-act",
                                     "before": w.get("before")},
                        "auto_triage": "published text closes the »…« quotation before the last article it inserts" if mid
                        else "published text leaves a »…« quotation open"})
    return out


# ------------------------------------------------------------------ F7
def f7(slug: str) -> list[dict]:
    hits: dict = {}
    last = latest(slug)
    for d, v in versions(slug):
        for a in v["articles"]:
            for p in a["paras"]:
                if d >= EURO_DAY:
                    for m in re.finditer(r"\d[\d.,]*\s*(?:kuna|kune|kn\b)", p):
                        hits.setdefault(("kuna", a["num"], m.group(0), p[:200]), []).append(d)
                if d >= PRIREZ_END and "prirez" in p.lower():
                    hits.setdefault(("prirez", a["num"], "prirez", p[:240]), []).append(d)
            if d >= PRIREZ_END and "prirez" in a.get("heading", "").lower():
                hits.setdefault(("prirez", a["num"], "heading", a["heading"]), []).append(d)
    out = []
    for (k, art, what, txt), ds in hits.items():
        out.append({"kind": "F7", "act": slug, "where": f"čl. {art}", "from": ds[0], "to": ds[-1], "live": ds[-1] == last,
                    "evidence": {"type": k, "match": what, "text": txt},
                    "auto_triage": ("kuna amount in text in force after the euro changeover" if k == "kuna"
                                    else "reference to prirez (surtax) after its abolition on 1 January 2024")})
    return out


# ------------------------------------------------------------------ NN metadata
def metadata(slug: str) -> list[dict]:
    out = []
    exc = json.loads((CORPUS / slug / "excluded.json").read_text(encoding="utf-8"))
    for e in exc:
        out.append({"kind": "META", "act": slug, "where": f"NN {e['eli']}", "from": None, "to": None, "live": True,
                    "evidence": e, "auto_triage": "ELI metadata lists this act as amending the base act, but it does not"})
    src = json.loads((CORPUS / slug / "sources.json").read_text(encoding="utf-8"))
    sys.path.insert(0, str(ROOT / "ingest"))
    import nn
    base = src[0]["eli"]
    rel = nn.metadata(base).get("rel", {})
    linked = set(rel.get("amended_by", [])) | set(rel.get("changed_by", []))
    if linked:
        for s in src[1:]:
            if s["eli"] not in linked:
                out.append({"kind": "META", "act": slug, "where": f"NN {s['eli']}", "from": s.get("in_force"), "to": None,
                            "live": True, "evidence": {"title": s["title"], "base": base},
                            "auto_triage": "amends the base act (by its title and first instruction) but is missing from the base act's amended_by metadata"})
    return out


# ------------------------------------------------------------------ gazette citations
NAME_RX = {  # the cited act's own name right before '(»Narodne novine«'
    "zpd": re.compile(r"(?<![a-zčćđšž])Zakon[a-z]*\s+o\s+porezu\s+na\s+dohodak\s*$"),
    "doprinosi": re.compile(r"(?<![a-zčćđšž])Zakon[a-z]*\s+o\s+doprinosima\s*$"),
    "opz": re.compile(r"(?<!provedbi )Opć[a-zčćđšž]*\s+porezn[a-zčćđšž]*\s+zakon[a-z]*\s*$"),
    "zlp": re.compile(r"(?<![a-zčćđšž])Zakon[a-z]*\s+o\s+lokalnim\s+porezima\s*$"),
    "pravilnik-pd": re.compile(r"(?<![a-zčćđšž])Pravilnik[a-z]*\s+o\s+porezu\s+na\s+dohodak\s*$"),
}
CIT = re.compile(r"\(»Narodne novine«,?\s*(?:br\.|broj)\s*([^)]*)\)")


def nn_nums(s: str) -> list[tuple[int, int]]:
    out = []
    for m in re.finditer(r"(\d{1,3})\s*/\s*(\d{2,4})", s):
        y = int(m.group(2))
        y = y + 2000 if y < 100 and y < 50 else (y + 1900 if y < 100 else y)
        out.append((int(m.group(1)), y))
    return out


def citations(slug: str) -> list[dict]:
    src = json.loads((CORPUS / slug / "sources.json").read_text(encoding="utf-8"))
    import nn
    from parse import parse_amending
    title = src[0]["title"]
    names = [title.lower(), genitive_title(title).lower()]
    stem = re.sub(r"^(zakon|pravilnik|opći porezni zakon)\s*", "", title.lower())
    known = {}
    for s in src:
        y, i, _ = s["eli"].split("/")
        known[(int(i), int(y))] = s["eli"]
    # corrections (ispravci) from the title index
    idx = ROOT / "data" / "nn_index.jsonl"
    indexed_years = set()
    corr = {}
    if idx.exists():
        for line in idx.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            y, i, _ = r["eli"].split("/")
            indexed_years.add(int(y))
            t = r["title"].lower()
            if t.startswith("ispravak") and stem and stem in t:
                corr[(int(i), int(y))] = r["eli"]
    out = []
    for s in src[1:]:
        am = parse_amending(nn.html(s["eli"]), s["eli"])
        pub = s["published"]
        expected = sorted([k for k, e in known.items() if
                           next(x for x in src if x["eli"] == e)["published"] < pub])
        for art in am["articles"]:
            for it in art["items"]:
                t = it["text"]
                for m in CIT.finditer(t):
                    pre = t[max(0, m.start() - 160):m.start()]
                    if not NAME_RX[slug].search(pre):
                        continue
                    cited = nn_nums(m.group(1))
                    bad = [c for c in cited if c not in known and c not in corr]
                    unverifiable = [c for c in bad if c[1] not in indexed_years]
                    wrong = [c for c in bad if c[1] in indexed_years]
                    missing = [c for c in expected if c not in cited]
                    if wrong or missing or unverifiable:
                        out.append({"kind": "CIT", "act": slug, "where": f"NN {s['eli']} čl. {art['num']}", "from": pub,
                                    "to": None, "live": None,
                                    "evidence": {"cited": m.group(1), "wrong": [f"{a}/{b}" for a, b in wrong],
                                                 "unverifiable": [f"{a}/{b}" for a, b in unverifiable],
                                                 "missing": [f"{a}/{b}" for a, b in missing],
                                                 "context": t[max(0, m.start() - 160):m.end() + 40]},
                                    "auto_triage": ("cites a gazette issue with no amendment or correction of this act" if wrong
                                                    else ("omits earlier amendment(s) from the citation list" if missing
                                                          else "cited issue not yet in the title index"))})
    return out


def main():
    rows = []
    for s in SLUGS:
        for fn in (f3, f4, f5, f7, metadata, citations):
            try:
                rows.extend(fn(s))
            except Exception as e:  # a broken detector must not hide the others
                rows.append({"kind": "ERROR", "act": s, "where": fn.__name__, "evidence": repr(e)})
    for i, r in enumerate(rows):
        r["id"] = f"{r['kind']}-{r['act']}-{i:04d}"
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "detect.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    stats: dict = {}
    for r in rows:
        stats[(r["kind"], r["act"])] = stats.get((r["kind"], r["act"]), 0) + 1
    for k in sorted(stats):
        print(k, stats[k])


if __name__ == "__main__":
    main()
