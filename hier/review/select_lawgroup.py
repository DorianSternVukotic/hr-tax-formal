"""Law-grouped, risk-ordered batches for the cheaper review pipeline.

Each batch is one parent law (the first in-force law the bylaw's preamble cites) with its bylaws, so the reviewer
reads that law once. Bylaws come from the same frame as the scaled review (in-force base bylaws of the listed kinds,
not spent, text >= 1500 chars, resting on a law in force), ordered by the select_scale risk score.

Calibration mode (default): groups that hold both already-reviewed bylaws (pilot or scale, still in force) and
unreviewed ones; per group up to CAL reviewed + NEW unreviewed (highest risk first). Groups are taken in order of
their best unreviewed score until about TARGET reviewed bylaws are in. The reviewed ones measure what the cheaper
pipeline misses (their confirmed findings are the reference); the new ones extend the corpus.

New mode (`new TARGET PER_GROUP`): no calibration; groups of bylaws not reviewed anywhere yet (pilot, scale,
earlier law-group batches), in order of their best score, up to PER_GROUP per group, until about TARGET bylaws.
Only bylaws published from 1995, and only groups with at least MIN_GROUP of them.

Pack mode (`pack TARGET MAX_LAWS MAX_BYLAWS`): for the tail that `new` leaves (groups with fewer than MIN_GROUP
bylaws from 1995). Several small groups go into one batch, up to MAX_LAWS laws and MAX_BYLAWS bylaws, groups in
order of their best score, until about TARGET bylaws. The batch's "law" is the slugs joined by "+"; the batch
folder holds every law once, as for any batch whose bylaws cite more than one law.

Output: hier/review/lawgroup_bylaws.json (rows as select_scale, plus "group", "calibration"),
        hier/review/lawgroup_batches.json ({batch id: {law, elis}}), appended, ids continue (G01, G02, ...)
Usage:  NN_OFFLINE=1 python -I -X utf8 hier/review/select_lawgroup.py [TARGET=30] [CAL=3] [NEW=3]
        NN_OFFLINE=1 python -I -X utf8 hier/review/select_lawgroup.py new [TARGET=80] [PER_GROUP=6]
        NN_OFFLINE=1 python -I -X utf8 hier/review/select_lawgroup.py pack [TARGET=60] [MAX_LAWS=3] [MAX_BYLAWS=5]
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import select_scale as S  # noqa: E402

C, nn, parse = S.C, S.nn, S.parse
MIN_GROUP = 3
KINDS = ("pravilnik", "uredba", "naredba", "naputak", "pravila", "odluka")


def gone_set() -> set[str]:
    out = set()
    for f in (HERE / "scale_out").glob("S*.json"):
        for x in json.loads(f.read_text(encoding="utf-8")):
            if x.get("category") == "none" and re.match(
                    r"\s*(?:Lapsed|Not reviewed because the bylaw is repealed|Repealed)", x.get("explanation") or ""):
                out.add(x.get("bylaw"))
    return out


def scored_rows() -> list[dict]:
    cat = json.loads((C.OUT / "bylaws.json").read_text(encoding="utf-8"))
    flags = defaultdict(Counter)
    for c in json.loads((C.OUT / "bylaw_candidates.json").read_text(encoding="utf-8")):
        if c.get("tier") in ("A", "B") and "eli" in c:
            flags[c["eli"]][c["check"]] += 1
    live = {l["slug"] for l in C.in_force_laws()}
    rows = []
    for c in cat:
        if c["role"] != "base" or c["status"] != "in_force?":
            continue
        if not c["title"].lower().startswith(KINDS) or S.spent(c["title"]):
            continue
        prim = next((b.get("law_slug") for b in c.get("basis", []) if b.get("law_slug") in live), None)
        if not prim:
            continue
        try:
            act = parse.parse_act(nn.html(c["eli"]), c["eli"])
        except FileNotFoundError:
            continue
        text = " ".join(p for a in act["articles"] for p in a["paras"])
        if len(text) < 1500:
            continue
        hits = {k: len(re.findall(rx, text, re.I)) for k, rx in S.RIGHTS.items()}
        per_k = 10000 / max(len(text), 1)
        score = sum(min(v * per_k, 3) for v in hits.values())
        score += sum(S.FLAG_W.get(f, 0) * min(m, 2) for f, m in flags[c["eli"]].items())
        if (c.get("issuer") or "").lower().startswith(("ministar", "ministr")):
            score += 1
        laws = sorted({b.get("law_slug") for b in c.get("basis", []) if b.get("law_slug") in live})
        rows.append({"eli": c["eli"], "title": c["title"], "issuer": c.get("issuer"), "published": c["published"],
                     "laws": laws, "group": prim, "score": round(score, 2), "chars": len(text),
                     "basis": c.get("basis", []), "basis_raw": c.get("basis_raw")})
    return rows


def main(target: int, cal: int, new: int, fresh: bool = False) -> None:
    pilot = {b["eli"] for b in json.loads((HERE / "pilot_bylaws.json").read_text(encoding="utf-8"))}
    scale = {b["eli"] for b in json.loads((HERE / "scale_bylaws.json").read_text(encoding="utf-8"))}
    reviewed = (pilot | scale) - gone_set()
    out_rows = HERE / "lawgroup_bylaws.json"
    out_b = HERE / "lawgroup_batches.json"
    prev_rows = json.loads(out_rows.read_text(encoding="utf-8")) if out_rows.exists() else []
    prev_b = json.loads(out_b.read_text(encoding="utf-8")) if out_b.exists() else {}
    done = {r["eli"] for r in prev_rows}
    rows = [r for r in scored_rows() if r["eli"] not in done]
    by = defaultdict(list)
    for r in rows:
        by[r["group"]].append(r)
    groups = []
    for law, rs in by.items():
        rs.sort(key=lambda r: -r["score"])
        rev = [r for r in rs if r["eli"] in reviewed]
        un = [r for r in rs if r["eli"] not in reviewed]
        if fresh:
            # incl. bylaws found lapsed there; bylaws from before 1995 are mostly spent wartime/transition acts, and
            # groups of fewer than MIN_GROUP bylaws save little (the law is read for one or two bylaws)
            un = [r for r in rs if r["eli"] not in pilot | scale and int(r["eli"][:4]) >= 1995]
            if len(un) >= MIN_GROUP:
                groups.append((un[0]["score"], law, [], un[:new]))
        elif rev and un:
            groups.append((un[0]["score"], law, rev[:cal], un[:new]))
    groups.sort(key=lambda g: -g[0])
    batches, picked, n_cal = {}, [], 0
    k = len(prev_b)
    for _, law, rev, un in groups:
        if (len(picked) if fresh else n_cal) >= target:
            break
        k += 1
        bid = f"G{k:02d}"
        for r in rev:
            r["calibration"] = True
        for r in un:
            r["calibration"] = False
        for r in rev + un:
            r["batch"] = bid
        batches[bid] = {"law": law, "elis": [r["eli"] for r in rev + un]}
        picked += rev + un
        n_cal += len(rev)
    out_rows.write_text(json.dumps(prev_rows + picked, ensure_ascii=False, indent=1), encoding="utf-8")
    out_b.write_text(json.dumps({**prev_b, **batches}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(rows), "frame bylaws not yet picked;", len(groups), "groups with reviewed+unreviewed;",
          len(batches), "batches,", n_cal, "calibration,", len(picked) - n_cal, "new")
    for bid, b in batches.items():
        rs = [r for r in picked if r["batch"] == bid]
        print(bid, b["law"], " | ".join(f"{'*' if r['calibration'] else ''}{r['eli']} {r['score']}" for r in rs))


def pack(target: int, max_laws: int, max_bylaws: int) -> None:
    pilot = {b["eli"] for b in json.loads((HERE / "pilot_bylaws.json").read_text(encoding="utf-8"))}
    scale = {b["eli"] for b in json.loads((HERE / "scale_bylaws.json").read_text(encoding="utf-8"))}
    out_rows = HERE / "lawgroup_bylaws.json"
    out_b = HERE / "lawgroup_batches.json"
    prev_rows = json.loads(out_rows.read_text(encoding="utf-8")) if out_rows.exists() else []
    prev_b = json.loads(out_b.read_text(encoding="utf-8")) if out_b.exists() else {}
    done = {r["eli"] for r in prev_rows}
    rows = [r for r in scored_rows()
            if r["eli"] not in done and r["eli"] not in pilot | scale and int(r["eli"][:4]) >= 1995]
    by = defaultdict(list)
    for r in rows:
        by[r["group"]].append(r)
    groups = []
    for law, rs in by.items():
        rs.sort(key=lambda r: -r["score"])
        groups.append((rs[0]["score"], law, rs[:max_bylaws]))
    groups.sort(key=lambda g: (-g[0], g[1]))
    batches, picked, cur = {}, [], []
    k = len(prev_b)

    def flush() -> None:
        nonlocal k
        if not cur:
            return
        k += 1
        bid = f"G{k:02d}"
        rs = [r for _, g in cur for r in g]
        for r in rs:
            r["calibration"] = False
            r["batch"] = bid
        batches[bid] = {"law": "+".join(law for law, _ in cur), "elis": [r["eli"] for r in rs]}
        picked.extend(rs)
        cur.clear()

    for _, law, rs in groups:
        n_cur = sum(len(g) for _, g in cur)
        if len(picked) + n_cur >= target:
            break
        if cur and (len(cur) >= max_laws or n_cur + len(rs) > max_bylaws):
            flush()
        cur.append((law, rs))
    flush()
    out_rows.write_text(json.dumps(prev_rows + picked, ensure_ascii=False, indent=1), encoding="utf-8")
    out_b.write_text(json.dumps({**prev_b, **batches}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(rows), "bylaws from 1995 not yet picked in", len(groups), "groups;", len(batches), "batches,",
          len(picked), "bylaws")
    for bid, b in batches.items():
        rs = [r for r in picked if r["batch"] == bid]
        print(bid, b["law"], " | ".join(f"{r['eli']} {r['score']}" for r in rs))


if __name__ == "__main__":
    if sys.argv[1:2] == ["pack"]:
        a = [int(x) for x in sys.argv[2:]]
        pack(*(a + [60, 3, 5][len(a):])[:3])
    elif sys.argv[1:2] == ["new"]:
        a = [int(x) for x in sys.argv[2:]]
        t, per = (a + [80, 6][len(a):])[:2]
        main(t, 0, per, fresh=True)
    else:
        a = [int(x) for x in sys.argv[1:]]
        main(*(a + [30, 3, 3][len(a):]))
