"""Fetch and consolidate every law in sweep/laws.json.

  python -I -X utf8 sweep/build_all.py prefetch [--all]     # network, rate-limited, resumable
  python -I -X utf8 sweep/build_all.py build [--workers 6] [--only slug ...] [--all]

By default only laws in force (by sweep/laws.json) are processed.  The base
for consolidation is the latest official consolidated text (pročišćeni tekst)
if one exists, else the original act; every later amendment from the title
index or the ELI metadata is applied with ingest/consolidate.py.  An amendment
linked only by metadata is kept if its first instruction names the law;
otherwise it is excluded and recorded (a metadata finding).

Output: sweep/corpus/<slug>/{versions/<date>.json, log.json, sources.json,
excluded.json}; sweep/build_status.json.
"""
from __future__ import annotations

import json
import multiprocessing as mp
import re
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ingest"))
sys.path.insert(0, str(ROOT / "sweep"))
import nn  # noqa: E402

LAWS = ROOT / "sweep" / "laws.json"
CORPUS = ROOT / "sweep" / "corpus"
STATUS = ROOT / "sweep" / "build_status.json"


def key(e: str) -> tuple[int, ...]:
    return tuple(int(x) for x in e.split("/"))


def plan(law: dict) -> tuple[str, list[str]]:
    base = law["pt"][-1] if law["pt"] else law["base"]
    ams = [a for a in law["amendments"] if key(a) > key(base)]
    return base, ams


def selected(all_laws: bool, only: list[str]) -> list[dict]:
    laws = json.loads(LAWS.read_text(encoding="utf-8"))["laws"]
    if only:
        return [l for l in laws if l["slug"] in only]
    return [l for l in laws if all_laws or l["in_force"]]


def metadata_links(base: str) -> list[str]:
    try:
        rel = nn.metadata(base).get("rel", {})
    except Exception:
        return []
    return [e for e in set(rel.get("amended_by", [])) | set(rel.get("changed_by", [])) if re.fullmatch(r"\d{4}/\d+/\d+", e)]


def prefetch(laws: list[dict]) -> None:
    t0, n = time.time(), 0
    for i, law in enumerate(laws):
        base, ams = plan(law)
        todo = [base] + ams + [e for e in metadata_links(base) if key(e) > key(base)]
        for e in todo:
            try:
                nn.metadata(e)
                nn.html(e)
                n += 1
            except Exception as ex:  # keep going; the build records what is missing
                print(f"  ! {law['slug']} {e}: {ex!r}", flush=True)
        if i % 25 == 0:
            print(f"{i}/{len(laws)} laws, {n} acts, {time.time() - t0:.0f}s", flush=True)


# ---------------------------------------------------------------- build
def law_rx(law: dict) -> re.Pattern:
    """Matches the law's name in any case, e.g. 'Zakona o radu', 'Kaznenom zakonu'."""
    k = law["key"]
    if k.startswith("u:"):
        return re.compile(r"ustavn\w*\s+zakon\w*\s+" + re.escape(k[2:]), re.I)
    if k.startswith("adj:"):
        adj, noun = k[4:].split("|")
        parts = adj.split(".")
        return re.compile(r"\s+".join(re.escape(p) + r"\w*" for p in parts) + r"\s+" + noun + r"\w*", re.I)
    return re.compile(r"zakon\w*\s+" + re.escape(k), re.I)


def build_one(law: dict) -> dict:
    import consolidate as C
    import parse
    from catalog import law_key

    t0 = time.time()
    slug = law["slug"]
    d = CORPUS / slug
    (d / "versions").mkdir(parents=True, exist_ok=True)
    for old in (d / "versions").glob("*.*"):
        old.unlink()
    base_eli, ams_idx = plan(law)
    rx = law_rx(law)
    base_md = nn.metadata(base_eli)
    base = parse.parse_act(nn.html(base_eli), base_eli)
    pub = base_md.get("date_publication") or f"{base_eli.split('/')[0]}-01-01"
    eif0 = C.entry_into_force({"articles": [{"items": [{"text": p} for p in a["paras"]]} for a in base["articles"]]}, pub)
    sources = [{"eli": base_eli, "title": base_md.get("title"), "published": pub, "in_force": eif0["date"],
                "role": "pročišćeni tekst" if law["pt"] and base_eli == law["pt"][-1] else "base"}]
    excluded, ams = [], []
    cand = sorted(set(ams_idx) | {e for e in metadata_links(base_eli) if key(e) > key(base_eli)}, key=key)
    for e in cand:
        md = nn.metadata(e)
        if not md.get("date_publication"):
            md["date_publication"] = f"{e.split('/')[0]}-01-01"
        am = parse.parse_amending(nn.html(e), e)
        first = next((it["text"] for a in am["articles"] for it in a["items"]), "")
        tk = None
        m = re.match(r"^(?:ustavni\s+)?(?:zakon|uredba)\s+o\s+(?:izmjen\w*|dopun\w*)(?:\s+i\s+(?:izmjen\w*|dopun\w*))?\s+(.+)$",
                     (md.get("title") or "").lower().strip())
        if m:
            tk = law_key(m.group(1))
        if tk != law["key"] and not rx.search(first[:300]):
            if e not in ams_idx:
                excluded.append({"eli": e, "title": md.get("title"), "first_instruction": first[:200],
                                 "reason": "NN metadata links it to this act, but it amends a different act"})
            continue
        ams.append((am, md))
        sources.append({"eli": e, "title": md.get("title"), "published": md["date_publication"],
                        "amends_in_metadata": md["rel"].get("amends", []), "parse_warnings": am.get("warnings", []),
                        "linked_in_metadata": e in cand and e not in ams_idx})
    v0 = C.Act.from_parsed(base).to_json()
    (d / "versions" / f"{eif0['date']}.json").write_text(json.dumps(v0, ensure_ascii=False), encoding="utf-8")
    log = []
    for eff, eli, snap, res, eif in C.consolidate(base, ams):
        for s in sources:
            if s["eli"] == eli:
                if eif.get("part_of"):
                    s.setdefault("parts_in_force", []).append(eff)
                else:
                    s["in_force"] = eff
                    s["entry_into_force"] = eif
        (d / "versions" / f"{eff}.json").write_text(json.dumps(snap.to_json(), ensure_ascii=False), encoding="utf-8")
        log.extend(res)
    (d / "log.json").write_text(json.dumps(log, ensure_ascii=False, indent=0), encoding="utf-8")
    (d / "sources.json").write_text(json.dumps(sources, ensure_ascii=False, indent=1), encoding="utf-8")
    (d / "excluded.json").write_text(json.dumps(excluded, ensure_ascii=False, indent=1), encoding="utf-8")
    stats: dict = {}
    for r in log:
        stats[r["status"]] = stats.get(r["status"], 0) + 1
    return {"slug": slug, "ok": True, "articles": len(v0["articles"]), "amendments": len(ams),
            "instructions": len(log), "stats": stats, "seconds": round(time.time() - t0, 1)}


def safe_build(law: dict) -> dict:
    try:
        return build_one(law)
    except Exception as e:
        return {"slug": law["slug"], "ok": False, "error": repr(e), "trace": traceback.format_exc()[-1500:]}


def build(laws: list[dict], workers: int) -> None:
    status = json.loads(STATUS.read_text(encoding="utf-8")) if STATUS.exists() else {}
    t0 = time.time()
    with mp.Pool(workers, maxtasksperchild=20) as pool:
        for i, r in enumerate(pool.imap_unordered(safe_build, laws)):
            status[r["slug"]] = r
            if i % 20 == 0 or not r["ok"]:
                print(f"{i + 1}/{len(laws)} {r['slug']} {'ok' if r['ok'] else 'ERROR ' + r['error'][:120]} "
                      f"{time.time() - t0:.0f}s", flush=True)
                STATUS.write_text(json.dumps(status, ensure_ascii=False, indent=1), encoding="utf-8")
    STATUS.write_text(json.dumps(status, ensure_ascii=False, indent=1), encoding="utf-8")
    ok = [r for r in status.values() if r["ok"]]
    agg: dict = {}
    for r in ok:
        for k, v in r["stats"].items():
            agg[k] = agg.get(k, 0) + v
    print(f"built {len(ok)}/{len(status)}; instructions {agg}")


if __name__ == "__main__":
    cmd = sys.argv[1]
    args = sys.argv[2:]
    all_laws = "--all" in args
    workers = int(args[args.index("--workers") + 1]) if "--workers" in args else 6
    only = [a for a in args[args.index("--only") + 1:] if not a.startswith("--")] if "--only" in args else []
    laws = selected(all_laws, only)
    if "--min-year" in args:
        y0 = int(args[args.index("--min-year") + 1])
        laws = [l for l in laws if l["year"] >= y0]
    if "--interval" in args:
        nn._MIN_INTERVAL = float(args[args.index("--interval") + 1])
    if cmd == "prefetch":
        prefetch(laws)
    elif cmd == "build":
        build(laws, workers)
