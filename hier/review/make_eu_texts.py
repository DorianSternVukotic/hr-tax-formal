"""Inputs for the review against EU law: hier/review/eu/<batch>/ with the Croatian acts and the EU acts to compare.

Batches: hier/review/eu_batches.json  {id: {"topic": ..., "laws": [slug], "bylaws": [eli], "eu": [celex], "note": ...}}
Writes per batch: README.txt (what to compare with what, status, Croatian notified measures, court cases),
law_<slug>_{today_UNVERIFIED,acts,SHAKY}.txt, <yyyy_n_m>/bylaw_*.txt, eu_<celex>.txt.
Usage:  NN_OFFLINE=1 python -I -X utf8 hier/review/make_eu_texts.py [E01 E02 ...]     (default: batches not built)
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "hier"), str(ROOT / "ingest"), str(ROOT / "sweep")]
import common as C  # noqa: E402
import eu_text as T  # noqa: E402
import nn  # noqa: E402
import parse  # noqa: E402
from build_all import law_rx  # noqa: E402
from make_shaky import shaky  # noqa: E402

LAWS = {l["slug"]: l for l in C.load_laws()}
CAT = {b["eli"]: b for b in json.loads((C.OUT / "bylaws.json").read_text(encoding="utf-8"))}
EU = json.loads((C.OUT / "eu_acts.json").read_text(encoding="utf-8"))
IDX: list[dict] = []


def idx() -> list[dict]:
    if not IDX:
        for l in (ROOT / "data/nn_index.jsonl").read_text(encoding="utf-8").splitlines():
            r = json.loads(l)
            r["title"] = r["title"].replace("\u00ad", "")
            IDX.append(r)
    return IDX


def act_txt(act: dict) -> str:
    out = []
    for a in act["articles"]:
        out.append(f"\nČlanak {a['num']}." + (f" [{a.get('heading')}]" if a.get("heading") else ""))
        out += a["paras"]
    return "\n".join(out)


def law_files(d: Path, slug: str) -> str:
    law = LAWS[slug]
    rx = law_rx(law)
    fam = [r for r in idx() if r["title"].lower().startswith(("zakon", "uredba", "ispravak", "odluka ustavnog", "rješenje ustavnog"))
           and rx.search(r["title"])]
    have = {r["eli"] for r in fam}
    extra = set([law["base"]] + list(law.get("pt") or []) + list(law.get("amendments") or [])) - have
    fam += [r for r in idx() if r["eli"] in extra]
    fam.sort(key=lambda r: tuple(int(x) for x in r["eli"].split("/")))
    acts = d / f"law_{slug}_acts.txt"
    acts.write_text("\n".join(
        [f"{law['title']} (slug {slug}); acts in NN whose title names this law (base, amendments, corrections, USRH decisions):"]
        + [f"  {r['eli']}  {r['title']}" for r in fam]
        + ["NOTE: laws are also amended inside other laws, and Constitutional Court decisions are titled only by case number."]),
        encoding="utf-8")
    t = C.law_text(slug)
    (d / f"law_{slug}_today_UNVERIFIED.txt").write_text(
        f"Our consolidated text of {law['title']} in force on {t['version']}. May miss amendments; verify against the NN acts in "
        f"law_{slug}_acts.txt.\n" + act_txt(t), encoding="utf-8")
    (d / f"law_{slug}_SHAKY.txt").write_text(shaky(slug, acts), encoding="utf-8")
    return f"{law['title']} (slug {slug}, base act {law['base']}, our text as of {t['version']})"


def bylaw_files(d: Path, eli: str) -> str:
    b = CAT[eli]
    sub = d / eli.replace("/", "_")
    sub.mkdir(exist_ok=True)
    h = nn.html(eli)
    head = "\n".join(t for k, t in parse.blocks(h)[:6] if k in ("title", "text"))
    (sub / "bylaw_as_published.txt").write_text(
        f"{b['title']}\nNN ELI {eli}, published {b['published']}, issuer: {b['issuer']}\n\n{head}\n" + act_txt(parse.parse_act(h, eli)),
        encoding="utf-8")
    vs = sorted((ROOT / "hier/bylaw_corpus" / eli.replace("/", "_") / "versions").glob("*.json"))
    if len(vs) > 1:
        (sub / "bylaw_consolidated_UNVERIFIED.txt").write_text(
            f"Our automatic consolidation as of {vs[-1].stem}; may be wrong.\n" + act_txt(json.loads(vs[-1].read_text(encoding="utf-8"))),
            encoding="utf-8")
    base = "; ".join(f"{x.get('name')} (čl. {', '.join(x.get('arts') or [])}, slug {x.get('law_slug')})" for x in b["basis"])
    return f"{b['title']} (ELI {eli}); legal basis: {base or b['basis_raw'][:200]}"


def eu_files(d: Path, celex: str) -> list[str]:
    a = EU.get(celex) or {}
    t = T.plain(celex, max_annex=40_000)
    got = T.file_of(celex)
    if t:
        (d / f"eu_{celex}.txt").write_text(t, encoding="utf-8")
    st = {"1": "in force", "0": "NO LONGER IN FORCE"}.get(a.get("force"), "status unknown")
    lines = [f"{celex}  {a.get('title') or '(no Croatian title)'}",
             f"    {st}; end of validity {a.get('end')}; replaced by {', '.join(a.get('repealed_by') or a.get('implicitly_repealed_by') or []) or '-'}",
             f"    text read: {got[1] + ' (' + got[2] + ')' if got else 'NOT AVAILABLE as HTML'}"]
    if a.get("hr_measures"):
        lines.append(f"    measures Croatia notified to the Commission ({len(a['hr_measures'])}):")
        lines += [f"      - {re.sub(r'\s+', ' ', t2 or m)[:200]}" for m, t2 in sorted(a["hr_measures"].items())[:40]]
    elif celex[5] == "L":
        lines.append("    no measure notified by Croatia in the Publications Office data (this does not prove that none exists)")
    if a.get("cases"):
        lines.append(f"    EU court cases interpreting it (texts not in the cache): {', '.join(a['cases'][:25])}")
    return lines


def build(bid: str, b: dict) -> None:
    d = HERE / "eu" / bid
    d.mkdir(parents=True, exist_ok=True)
    out = [f"Batch {bid}: {b.get('topic', '')}", b.get("note", ""), "", "Croatian acts to review:"]
    out += ["  - " + law_files(d, s) for s in b.get("laws", [])]
    out += ["  - " + bylaw_files(d, e) for e in b.get("bylaws", [])]
    out += ["", "EU acts to compare them with:"]
    for c in b["eu"]:
        out += eu_files(d, c)
    (d / "README.txt").write_text("\n".join(out), encoding="utf-8")
    size = sum(f.stat().st_size for f in d.rglob("*.txt")) // 1000
    miss = [c for c in b["eu"] if not T.file_of(c)]
    print(bid, len(b.get("laws", [])), "laws,", len(b.get("bylaws", [])), "bylaws,", len(b["eu"]), "EU acts,", size, "kB", f"MISSING {miss}" if miss else "")


def main() -> None:
    batches = json.loads((HERE / "eu_batches.json").read_text(encoding="utf-8"))
    for bid in sys.argv[1:] or [x for x in batches if not (HERE / "eu" / x).exists()]:
        build(bid, batches[bid])


if __name__ == "__main__":
    main()
