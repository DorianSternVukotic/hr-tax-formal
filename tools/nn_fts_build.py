"""Izrađuje kazalo za pretragu cijelog teksta (SQLite FTS5) nad lokalnom predmemorijom Narodnih novina.

    NN_OFFLINE=1 python -I -X utf8 tools/nn_fts_build.py               # izrada ili nastavak, zatim optimizacija
    NN_OFFLINE=1 python -I -X utf8 tools/nn_fts_build.py --max-seconds 500   # uredno stane; ponovno pokretanje nastavlja
    NN_OFFLINE=1 python -I -X utf8 tools/nn_fts_build.py --rebuild     # ispočetka

Čita samo lokalne datoteke (bez mreže): HTML svakog spremljenog akta u data/raw/ (kako bi ga pročitao nn.html(eli)) i naše
pročišćene zakone u sweep/corpus/<slug>/versions/ (inačicu na snazi danas; UNVERIFIED, izrađenu strojno).
Piše data/nn_fts.sqlite (git zanemaruje data/; nikad je ne spremajte u git). Pretražuje se s tools/nn_search.py.

Jedan redak FTS5 po članku:
  kind 'nn'  : akt NN-a kako je objavljen. Svaki akt ima redak 'preamble': sav tekst prije prvog članka (donositelj,
               pravna osnova "Na temelju članka ...", kod zakona odluka o proglašenju). Obični akti: jedan redak po
               članku (parse.parse_act) i retci 'appendix' (završne odredbe izmjena otisnute iza pročišćenog teksta).
               Izmjene (naslov s izmjen/dopun): jedan redak po članku izmjene, s njezinim uputama i novim tekstom u
               navodnicima (parse.parse_amending), pa je 'čl. 12' vlastiti članak izmjene. Akti bez članaka (većina
               odluka): jedan redak po točki s rimskim brojem (art 'I', 'II', ...) ili po odsječku od ~3000 znakova
               (art 'p1', 'p2', ...).
  kind 'law' : naš pročišćeni tekst zakona na snazi danas, jedan redak po članku, eli = osnovni akt zakona.
Tablice uz kazalo: acts (jedan redak po aktu), laws (svi zakoni iz sweep/laws.json, s pročišćenim tekstom ili bez njega) i
family (slug zakona -> akti NN-a tog zakona: osnovni, izmjene, pročišćeni tekstovi, ispravci), koju koristi
tools/nn_search.py --law.
Tokenizer: unicode61 s remove_diacritics 2, pa 'ovlast*' pogađa i 'ovlašt...'. Samo standardna biblioteka.
Puna izrada: oko 2 minute s 12 radnih procesa, oko 1,2 GB.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime
import json
import os
import re
import sqlite3
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "ingest")]
import nn  # noqa: E402  (local cache paths only; never fetches here)
import parse  # noqa: E402

DB = ROOT / "data" / "nn_fts.sqlite"
RAW = ROOT / "data" / "raw"
CORPUS = ROOT / "sweep" / "corpus"
FILE_RE = re.compile(r"^_eli_sluzbeni_(\d{4})_(\d+)_(\d+)_hrv_html_[0-9a-f]{16}\.html$")
AMEND_RE = re.compile(r"\b(izmjen|dopun)", re.I)
ROMAN_RE = re.compile(r"^([IVXLC]+)\.?$")
CHUNK = 3000
SCHEMA = """
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS acts(id TEXT PRIMARY KEY, kind TEXT, eli TEXT, slug TEXT, type TEXT, year INT,
                                title TEXT, version TEXT, nrows INT, parser TEXT);
CREATE TABLE IF NOT EXISTS family(slug TEXT, eli TEXT, role TEXT, PRIMARY KEY(slug, eli));
CREATE TABLE IF NOT EXISTS laws(slug TEXT PRIMARY KEY, title TEXT, base TEXT, consolidated INT);
CREATE INDEX IF NOT EXISTS family_eli ON family(eli);
CREATE VIRTUAL TABLE IF NOT EXISTS fts USING fts5(
    title, heading, text,
    eli UNINDEXED, art UNINDEXED, kind UNINDEXED, type UNINDEXED, year UNINDEXED, slug UNINDEXED,
    tokenize = "unicode61 remove_diacritics 2");
"""


def act_type(title: str) -> str:
    """First word of the title, lowercased: zakon, pravilnik, uredba, odluka, naredba, ..."""
    m = re.match(r"\s*(?:Izvadak iz\s+)?([A-Za-zČĆĐŠŽčćđšž]+)", title or "")
    return m.group(1).lower() if m else ""


def chunks(paras: list[str], size: int = CHUNK) -> list[str]:
    out, cur = [], []
    n = 0
    for p in paras:
        if cur and n + len(p) > size:
            out.append("\n".join(cur))
            cur, n = [], 0
        cur.append(p)
        n += len(p) + 1
    if cur:
        out.append("\n".join(cur))
    return out


def no_article_rows(paras: list[str]) -> list[tuple[str, str, str]]:
    """Rows for an act without articles: by Roman-numeral point if it has them, else by size."""
    idx = [i for i, p in enumerate(paras) if ROMAN_RE.match(p.strip())]
    rows: list[tuple[str, str, str]] = []
    if len(idx) >= 2:
        if idx[0] > 0:
            rows += [("preamble", "", t) for t in chunks(paras[:idx[0]])]
        for j, i in enumerate(idx):
            end = idx[j + 1] if j + 1 < len(idx) else len(paras)
            body = paras[i + 1:end]
            if body:
                rows.append((ROMAN_RE.match(paras[i].strip()).group(1), "", "\n".join(body)))
        return rows
    return [(f"p{k + 1}", "", t) for k, t in enumerate(chunks(paras))]


def parse_file(job: tuple[str, str, str]) -> tuple[str, str, list[tuple[str, str, str]], str]:
    """Worker: (eli, path, index title) -> (eli, parser, rows[(art, heading, text)], error)."""
    eli, path, title = job
    try:
        doc = Path(path).read_bytes().decode("utf-8")
    except Exception as e:  # unreadable cache file
        return eli, "error", [], f"read: {e}"
    rows: list[tuple[str, str, str]] = []
    try:
        # everything before the first article: the "Na temelju ..." legal basis, issuer, title (parse.parse_act
        # starts at the act's own title and so drops the legal basis line of bylaws and decisions)
        bl = [(k, t) for k, t in parse.blocks(doc) if not re.fullmatch(r"\d+", t.strip())]
        first = next((i for i, (k, _) in enumerate(bl) if k == "art"), len(bl))
        pre = [t for _, t in bl[:first]]
        if AMEND_RE.search(title or "") and act_type(title) != "odluka":
            a = parse.parse_amending(doc, eli)
            for ar in a["articles"]:
                parts = []
                for it in ar["items"]:
                    parts.append(it["text"])
                    parts += [t for _, t in it["payload"]]
                if parts:
                    rows.append((ar["num"], ar.get("heading", ""), "\n".join(parts)))
            if rows:
                return eli, "amending", [("preamble", "", t) for t in chunks(pre)] + rows, ""
        a = parse.parse_act(doc, eli)
        if a["articles"]:
            rows += [("preamble", "", t) for t in chunks(pre)]
            seen: dict[str, int] = {}
            for ar in a["articles"]:
                num = ar["num"]
                if num in seen:   # repeated number (e.g. an annex restarting at 1): keep both, disambiguated
                    seen[num] += 1
                    num = f"{num}#{seen[num]}"
                else:
                    seen[num] = 1
                rows.append((num, ar.get("heading", ""), "\n".join(ar["paras"])))
            if a.get("appendix"):
                rows += [("appendix", "", t) for t in chunks(a["appendix"])]
            return eli, "act", rows, ""
        # no articles: all blocks of the act (parse_act's preamble would lose the legal basis line)
        return eli, "noart", no_article_rows([t for _, t in bl]), ""
    except Exception as e:
        return eli, "error", [], f"parse: {type(e).__name__}: {e}"


def cached_acts() -> list[tuple[str, Path]]:
    out = []
    for f in RAW.iterdir():
        m = FILE_RE.match(f.name)
        if not m:
            continue
        eli = f"{m.group(1)}/{int(m.group(2))}/{int(m.group(3))}"
        if nn._cache_path(nn.eli_url(eli) + "/hrv/html", ".html").name != f.name:
            continue   # not the file nn.html(eli) reads
        out.append((eli, f))
    out.sort(key=lambda x: tuple(int(p) for p in x[0].split("/")))
    return out


def load_titles() -> dict[str, str]:
    t = {}
    with open(ROOT / "data" / "nn_index.jsonl", encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            t[r["eli"]] = r["title"]
    return t


def build_nn(con: sqlite3.Connection, workers: int, deadline: float, batch: int) -> bool:
    titles = load_titles()
    done = {r[0] for r in con.execute("SELECT id FROM acts WHERE kind='nn'")}
    todo = [(eli, f) for eli, f in cached_acts() if eli not in done]
    total = len(done) + len(todo)
    print(f"NN acts: {total} cached, {len(done)} already indexed, {len(todo)} to do", flush=True)
    t0 = time.time()
    k = 0
    with cf.ProcessPoolExecutor(max_workers=workers) as ex:
        for start in range(0, len(todo), batch):
            part = todo[start:start + batch]
            jobs = [(eli, str(f), titles.get(eli, "")) for eli, f in part]
            res = list(ex.map(parse_file, jobs, chunksize=8))
            with con:
                for eli, parser, rows, err in res:
                    title = titles.get(eli, "")
                    typ = act_type(title)
                    year = int(eli.split("/")[0])
                    con.executemany(
                        "INSERT INTO fts(title, heading, text, eli, art, kind, type, year, slug) VALUES (?,?,?,?,?,?,?,?,?)",
                        [(title, h, t, eli, a, "nn", typ, year, "") for a, h, t in rows if t.strip()])
                    con.execute("INSERT OR REPLACE INTO acts VALUES (?,?,?,?,?,?,?,?,?,?)",
                                (eli, "nn", eli, "", typ, year, title, "", len(rows), parser + (f": {err}" if err else "")))
            k += len(part)
            el = time.time() - t0
            print(f"  {len(done) + k}/{total} acts  {el:.0f}s  ({k / el:.0f} acts/s)  last {part[-1][0]}", flush=True)
            if time.time() > deadline and start + batch < len(todo):
                print("time limit reached: rerun to resume", flush=True)
                return False
    return True


def build_laws(con: sqlite3.Connection) -> None:
    today = datetime.date.today().isoformat()
    con.execute("DELETE FROM fts WHERE kind='law'")
    con.execute("DELETE FROM acts WHERE kind='law'")
    con.execute("DELETE FROM family")
    n = rows = 0
    with con:
        for d in sorted(CORPUS.iterdir()):
            vs = sorted(f for f in (d / "versions").glob("*.json") if f.stem <= today) if (d / "versions").is_dir() else []
            srcp = d / "sources.json"
            src = json.loads(srcp.read_text(encoding="utf-8")) if srcp.exists() else []
            for s in src:
                if s.get("eli"):
                    con.execute("INSERT OR IGNORE INTO family VALUES (?,?,?)", (d.name, s["eli"], s.get("role", "")))
            if not vs:
                continue
            v = json.loads(vs[-1].read_text(encoding="utf-8"))
            base = next((s["eli"] for s in src if s.get("role") == "base"), v.get("eli", ""))
            title = next((s["title"] for s in src if s.get("role") == "base"), v.get("title", ""))
            year = int(base.split("/")[0]) if base else 0
            arts = [(a["num"], a.get("heading", ""), "\n".join(a.get("paras", []))) for a in v.get("articles", [])]
            con.executemany(
                "INSERT INTO fts(title, heading, text, eli, art, kind, type, year, slug) VALUES (?,?,?,?,?,?,?,?,?)",
                [(title, h, t, base, a, "law", "zakon", year, d.name) for a, h, t in arts if t.strip()])
            con.execute("INSERT OR REPLACE INTO acts VALUES (?,?,?,?,?,?,?,?,?,?)",
                        ("law:" + d.name, "law", base, d.name, "zakon", year, title, vs[-1].stem, len(arts), "corpus"))
            n += 1
            rows += len(arts)
        # every law we know of (also those without a consolidated text): title, base act and the NN acts of its
        # family (amendments, pročišćeni tekstovi, corrections), for --law
        con.execute("DELETE FROM laws")
        lj = ROOT / "sweep" / "laws.json"
        known = json.loads(lj.read_text(encoding="utf-8"))["laws"] if lj.exists() else []
        cons = {r[0]: r[1] for r in con.execute("SELECT slug, title FROM acts WHERE kind='law'")}
        for law in known:
            s = law["slug"]
            con.execute("INSERT OR REPLACE INTO laws VALUES (?,?,?,?)",
                        (s, law.get("title", ""), law.get("base", ""), int(s in cons)))
            for role, key in (("base", "base"), ("amendment", "amendments"), ("pt", "pt"), ("correction", "corrections")):
                vals = law.get(key) or []
                for e in ([vals] if isinstance(vals, str) else vals):
                    if isinstance(e, str) and re.fullmatch(r"\d{4}/\d+/\d+", e):
                        con.execute("INSERT OR IGNORE INTO family VALUES (?,?,?)", (s, e, role))
        for s, t in cons.items():   # consolidated laws missing from laws.json
            con.execute("INSERT OR IGNORE INTO laws VALUES (?,?,?,1)",
                        (s, t, con.execute("SELECT eli FROM acts WHERE id=?", ("law:" + s,)).fetchone()[0]))
    nl = con.execute("SELECT count(*) FROM laws").fetchone()[0]
    print(f"consolidated laws: {n} laws, {rows} article rows (versions in force on {today}); {nl} laws known",
          flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=str(DB))
    ap.add_argument("--workers", type=int, default=max(1, min(12, (os.cpu_count() or 2) - 2)))
    ap.add_argument("--max-seconds", type=float, default=1e9, help="stop after this many seconds; rerun to resume")
    ap.add_argument("--batch", type=int, default=800, help="acts per commit")
    ap.add_argument("--rebuild", action="store_true", help="delete the database and start again")
    ap.add_argument("--no-optimize", action="store_true")
    args = ap.parse_args()
    if os.environ.get("NN_OFFLINE") != "1":
        sys.exit("set NN_OFFLINE=1 (this script reads the local cache only)")
    db = Path(args.db)
    if args.rebuild and db.exists():
        db.unlink()
    db.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    deadline = t0 + args.max_seconds
    con = sqlite3.connect(db)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA synchronous=NORMAL")
    con.executescript(SCHEMA)
    finished = build_nn(con, args.workers, deadline, args.batch)
    if finished:
        build_laws(con)
        if not args.no_optimize:
            print("optimising the FTS index ...", flush=True)
            con.execute("INSERT INTO fts(fts) VALUES('optimize')")
            con.commit()
        with con:
            stats = {r[0]: r[1] for r in con.execute("SELECT kind, count(*) FROM fts GROUP BY kind")}
            nacts = con.execute("SELECT count(*) FROM acts WHERE kind='nn'").fetchone()[0]
            err = con.execute("SELECT count(*) FROM acts WHERE parser LIKE 'error%'").fetchone()[0]
            manifest = ROOT / "tools" / "data_manifest.json"
            tag = json.loads(manifest.read_text(encoding="utf-8")).get("tag", "") if manifest.exists() else ""
            for k, v in {"built_utc": datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%MZ"),
                         "data_tag": tag, "nn_acts": nacts, "nn_rows": stats.get("nn", 0),
                         "law_rows": stats.get("law", 0), "parse_errors": err,
                         "tokenizer": "unicode61 remove_diacritics 2"}.items():
                con.execute("INSERT OR REPLACE INTO meta VALUES (?,?)", (k, str(v)))
        con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        print(f"done: {nacts} NN acts ({err} parse errors), rows {stats}", flush=True)
    con.close()
    size = sum(p.stat().st_size for p in db.parent.glob(db.name + "*"))
    print(f"this run {time.time() - t0:.0f}s; database {size / 1e6:.0f} MB at {db}", flush=True)


if __name__ == "__main__":
    main()
