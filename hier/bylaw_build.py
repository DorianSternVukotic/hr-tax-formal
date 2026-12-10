"""Consolidate every base bylaw that the catalogue presumes in force with its
amending acts (the engine built for laws: ingest/consolidate.py).

Output: hier/bylaw_corpus/<y_i_n>/{versions/<date>.json, log.json, sources.json}
        hier/out/bylaw_build.json  (per act: amendments applied / failed)
Usage:  NN_OFFLINE=1 python -I -X utf8 hier/bylaw_build.py [--workers 6]
"""
from __future__ import annotations

import json
import multiprocessing as mp
import sys
import time
import traceback
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

CORPUS = C.ROOT / "hier" / "bylaw_corpus"


def key(e: str) -> tuple[int, ...]:
    return tuple(int(x) for x in e.split("/"))


def build_one(rec: dict) -> dict:
    import consolidate as K
    import nn
    import parse
    eli = rec["eli"]
    d = CORPUS / eli.replace("/", "_")
    (d / "versions").mkdir(parents=True, exist_ok=True)
    for old in (d / "versions").glob("*.json"):
        old.unlink()
    base = parse.parse_act(nn.html(eli), eli)
    pub = rec["published"] or f"{eli[:4]}-01-01"
    eif0 = K.entry_into_force({"articles": [{"items": [{"text": p} for p in a["paras"]]} for a in base["articles"]]}, pub)
    sources = [{"eli": eli, "title": rec["title"], "published": pub, "in_force": eif0["date"], "role": "base",
                "entry_into_force": eif0}]
    ams = []
    for e in sorted(rec.get("amended_by", []), key=key):
        if key(e) <= key(eli):
            continue
        h = nn.html(e)
        am = parse.parse_amending(h, e)
        from vacatio import pub_date
        md = {"date_publication": pub_date(h) or f"{e[:4]}-01-01", "eli": e}
        ams.append((am, md))
        sources.append({"eli": e, "published": md["date_publication"], "parse_warnings": am.get("warnings", [])})
    v0 = K.Act.from_parsed(base).to_json()
    (d / "versions" / f"{eif0['date']}.json").write_text(json.dumps(v0, ensure_ascii=False), encoding="utf-8")
    log = []
    for eff, e, snap, res, eif in K.consolidate(base, ams):
        for s in sources:
            if s["eli"] == e and not eif.get("part_of"):
                s["in_force"] = eff
                s["entry_into_force"] = eif
        (d / "versions" / f"{eff}.json").write_text(json.dumps(snap.to_json(), ensure_ascii=False), encoding="utf-8")
        for r in res:
            r["amend"] = e
        log.extend(res)
    (d / "log.json").write_text(json.dumps(log, ensure_ascii=False, indent=0), encoding="utf-8")
    (d / "sources.json").write_text(json.dumps(sources, ensure_ascii=False, indent=1), encoding="utf-8")
    st = Counter(r["status"] for r in log)
    return {"eli": eli, "ok": True, "amendments": len(ams), "articles": len(v0["articles"]), "stats": dict(st)}


def safe(rec: dict) -> dict:
    try:
        return build_one(rec)
    except Exception as e:  # one bad act must not stop the run
        return {"eli": rec["eli"], "ok": False, "error": f"{type(e).__name__}: {e}", "tb": traceback.format_exc()[-800:]}


def main(workers: int) -> None:
    cat = json.loads((C.OUT / "bylaws.json").read_text(encoding="utf-8"))
    todo = [c for c in cat if c["role"] == "base" and c["status"] in ("in_force?", "superseded?")]
    t0 = time.time()
    out = []
    with mp.Pool(workers) as pool:
        for i, r in enumerate(pool.imap_unordered(safe, todo, chunksize=8), 1):
            out.append(r)
            if i % 500 == 0:
                print(f"{i}/{len(todo)} {time.time() - t0:.0f}s", flush=True)
    C.write("bylaw_build.json", out)
    tot = Counter()
    for r in out:
        tot.update(r.get("stats", {}))
    print(len(out), "built;", sum(not r["ok"] for r in out), "errors;", dict(tot))


if __name__ == "__main__":
    w = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 6
    main(w)
