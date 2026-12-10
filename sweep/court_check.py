"""Constitutional Court decisions, ispravci and authentic interpretations that
touch a law with a verified finding.

  python -I -X utf8 sweep/court_check.py [--fetch]

The consolidator does not apply decisions of the Ustavni sud that annul
provisions (»ukida se članak …«), so a finding can rest on an article that is
no longer in force.  Every law's own gazette-citation list (in its latest
amending act) names the issues of such decisions; the issues that hold no act
of the law family are looked up in the NN index, and each decision, ispravak
or vjerodostojno tumačenje found there is read (fetched at most 2 per second
with --fetch).  Its operative part is matched against the articles each
finding rests on (the citing article and the target article).

Writes sweep/out/court_check.json: per law, the instruments found with their
operative text, and the findings whose articles the operative text names.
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
from repeals import nums  # noqa: E402
from build_all import law_rx  # noqa: E402

OUT = ROOT / "sweep" / "out" / "court_check.json"
CIT = re.compile(r"\(\s*»?\s*Narodne\s+novine\s*«?,?\s*(?:br\.|broj)\s*([^)]*)\)", re.I)
INSTR = re.compile(r"Odluk\w*\s+(?:i\s+Rješenj\w*\s+)?Ustavnog\s+suda|Rješenj\w*\s+Ustavnog\s+suda|Ispravak|"
                   r"[Vv]jerodostojno\s+tumačenje", re.I)


def ey(e: str) -> tuple[int, int]:
    y, i, _ = e.split("/")
    return int(i), int(y)


def blocks(eli: str, fetch: bool) -> list[str] | None:
    url = nn.eli_url(eli) + "/hrv/html"
    if not fetch and not nn._cache_path(url, ".html").exists():
        return None
    try:
        return [t for k, t in parse.blocks(nn.html(eli)) if k != "table"]
    except Exception:
        return None


def operative(bl: list[str]) -> str:
    """The operative part of a decision: the blocks before the reasons."""
    out = []
    for t in bl:
        if re.match(r"^\s*O\s*b\s*r\s*a\s*z\s*l\s*o\s*ž\s*e\s*n\s*j\s*e", t):
            break
        out.append(t)
    return "\n".join(out[:40])


def main(fetch: bool) -> None:
    if fetch:
        nn._MIN_INTERVAL = max(getattr(nn, "_MIN_INTERVAL", 0.5), 0.5)
    laws = {l["slug"]: l for l in json.loads((ROOT / "sweep" / "laws.json").read_text(encoding="utf-8"))["laws"]}
    findings = json.loads((ROOT / "sweep" / "findings.json").read_text(encoding="utf-8"))
    cands = {c["cid"]: c for c in json.loads((ROOT / "sweep" / "out" / "candidates.json").read_text(encoding="utf-8"))}
    index: dict = {}
    with open(ROOT / "data" / "nn_index.jsonl", encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            index.setdefault(ey(r["eli"]), []).append(r)
    by_law: dict = {}
    for f in findings:
        by_law.setdefault(f["act"], []).append(f)
    result = {}
    missing = 0
    for slug, fs in sorted(by_law.items()):
        l = laws.get(slug)
        if not l:
            continue
        fam = [l["base"]] + l["amendments"] + l["pt"] + l.get("corrections", [])
        fam_issues = {ey(e) for e in fam}
        cited: set = set()
        for e in sorted(fam, key=lambda e: (int(e.split("/")[0]), int(e.split("/")[1])))[-3:]:
            bl = blocks(e, fetch)
            if bl is None:
                missing += 1
                continue
            rx = law_rx(l)
            for t in bl[:60]:
                for m in CIT.finditer(t):
                    pre = t[max(0, m.start() - 300):m.start()]
                    if list(rx.finditer(pre)):
                        cited |= set(nums(m.group(1)))
        extra = sorted(cited - fam_issues, key=lambda x: (x[1], x[0]))
        instruments = []
        for iss in extra:
            for r in index.get(iss, []):
                if not INSTR.search(r.get("title", "")):
                    continue
                bl = blocks(r["eli"], fetch)
                if bl is None:
                    instruments.append({"eli": r["eli"], "title": r["title"], "operative": None})
                    continue
                op = operative(bl)
                if not list(law_rx(l).finditer(op)) and "Zakon" not in op:
                    continue
                instruments.append({"eli": r["eli"], "title": r["title"], "operative": op[:3000]})
        hits = []
        for f in fs:
            c = cands.get(f.get("cid") or "", {})
            arts = set()
            if c.get("art"):
                arts.add(c["art"])
            for k in ("where", "summary"):
                for a in re.findall(r"(?:čl\.|[Aa]rticle|[Aa]rt\.|članak|članka)\s*(\d+\.?[a-z]?)", f.get(k) or ""):
                    arts.add(a.rstrip("."))
            for ins in instruments:
                op = ins.get("operative") or ""
                if not re.search(r"ukida|poništava|prestaj", op):
                    continue
                named = [a for a in arts if re.search(rf"član\w*\s+(?:[\d.,\s]*(?:i|do|–|-)\s*)?{re.escape(a)}\.", op)]
                if named:
                    hits.append({"finding": f["id"], "live": f.get("live"), "arts": sorted(arts),
                                 "named": named, "instrument": ins["eli"]})
        if instruments:
            result[slug] = {"instruments": instruments, "hits": hits}
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    n_ins = sum(len(v["instruments"]) for v in result.values())
    n_hit = sum(len(v["hits"]) for v in result.values())
    print(f"{len(by_law)} laws with findings; {n_ins} court decisions / corrections / interpretations found in "
          f"{len(result)} laws; {n_hit} findings whose article the operative part names; {missing} acts not cached")
    for slug, v in result.items():
        for h in v["hits"]:
            print(f"  {h['finding']} ({slug}, live={h['live']}): arts {h['named']} named in {h['instrument']}")


def all_ui(fetch: bool) -> None:
    """Second route: every abstract-review decision (U-I-…) in the NN index,
    whether or not a law's citation list names it.  A finding is flagged when a
    decision's operative part annuls something ('ukida', 'poništava'), names the
    finding's law and names one of the articles the finding rests on."""
    if fetch:
        nn._MIN_INTERVAL = 0.5
    laws = {l["slug"]: l for l in json.loads((ROOT / "sweep" / "laws.json").read_text(encoding="utf-8"))["laws"]}
    findings = json.loads((ROOT / "sweep" / "findings.json").read_text(encoding="utf-8"))
    cands = {c["cid"]: c for c in json.loads((ROOT / "sweep" / "out" / "candidates.json").read_text(encoding="utf-8"))}
    decisions = []
    with open(ROOT / "data" / "nn_index.jsonl", encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            if re.search(r"Ustavnog suda", r.get("title", "")) and re.search(r"U-I-\d", r.get("title", "")):
                decisions.append(r)
    # newest first: recent decisions bear on the live findings
    decisions.sort(key=lambda r: tuple(-int(x) for x in r["eli"].split("/")))
    if "--since" in sys.argv:
        since = int(sys.argv[sys.argv.index("--since") + 1])
        decisions = [r for r in decisions if int(r["eli"].split("/")[0]) >= since]
    ops = {}
    for k, r in enumerate(decisions):
        bl = blocks(r["eli"], fetch)
        if bl is not None:
            op = operative(bl)
            if re.search(r"ukida|poništava", op):
                ops[r["eli"]] = (r["title"], op)
        if k % 100 == 0:
            print(f"{k}/{len(decisions)} decisions read", flush=True)
    hits = []
    for f in findings:
        l = laws.get(f["act"])
        if not l:
            continue
        c = cands.get(f.get("cid") or "", {})
        arts = {c["art"]} if c.get("art") else set()
        for k in ("where", "summary"):
            for a in re.findall(r"(?:čl\.|[Aa]rticles?|[Aa]rt\.|članak|članka)\s*(\d+\.?[a-z]?)", f.get(k) or ""):
                arts.add(a.rstrip("."))
        rx = law_rx(l)
        for eli, (title, op) in ops.items():
            for m in rx.finditer(op):
                # the clause naming the law: from the sentence start up to the law name
                start = max(op.rfind("\n", 0, m.start()), op.rfind(". ", 0, m.start() - 200) if m.start() > 200 else -1)
                clause = op[start + 1:m.end()]
                named = [a for a in arts if re.search(rf"član\w*\s+(?:[\d.,\s]*(?:i|do|–|-)\s*)?{re.escape(a)}\.", clause)]
                if named and re.search(r"ukida|poništava", clause):
                    hits.append({"finding": f["id"], "law": f["act"], "live": f.get("live"), "named": named,
                                 "decision": eli, "title": title, "clause": clause[-600:]})
                    break
    (ROOT / "sweep" / "out" / "court_check_ui.json").write_text(json.dumps(hits, ensure_ascii=False, indent=1),
                                                                 encoding="utf-8")
    print(f"{len(decisions)} U-I decisions; {len(ops)} annul something; {len(hits)} finding/decision pairs to read")
    for h in hits:
        print(f"  {h['finding']} ({h['law']}, live={h['live']}): {h['named']} in {h['decision']}")


if __name__ == "__main__":
    if "--all-ui" in sys.argv:
        all_ui("--fetch" in sys.argv[1:])
    else:
        main("--fetch" in sys.argv[1:])
