"""The NN Kazalo: the official yearly list of acts in the official part of Narodne novine.

One file per year from https://narodne-novine.nn.hr/get_index_file.aspx?year=<Y>&type=csv
(tab-separated despite type=csv, UTF-8 with BOM, CRLF, "-" means empty). Columns: Izdanje,
Broj dokumenta, Naziv dokumenta, Vrsta dokumenta, Podvrsta dokumenta (ako je ...), Cjeloviti
dokument/izmjene/dopune/ukinut, Donositelj dokumenta, Poveznica (the ELI URL).

    python -I -X utf8 ingest/kazalo.py fetch [Y0 Y1]       live (fetch-* task only): data/raw/kazalo/kazalo_<Y>.tsv
    NN_OFFLINE=1 python -I -X utf8 ingest/kazalo.py build    data/nn_kazalo.jsonl, one row per ELI
    NN_OFFLINE=1 python -I -X utf8 ingest/kazalo.py diff     Kazalo against data/nn_index.jsonl: data/kazalo_diff.json
    python -I -X utf8 ingest/kazalo.py fill [--new-since N] [--only-new]   live: index and fetch the acts only the Kazalo
                                                           lists (data/kazalo_fill.json); with --new-since N
                                                           also fetch index rows from line N on (laws, bylaws, USRH)

Live steps keep the 0.4 s spacing of ingest/nn.py, run one request at a time and stop at the first
refusal (nn.RETRIES = 0). A year answered with HTTP 404 is skipped (on 2026-12-16 NN had no file for
1999, 2008, 2013 and 2023-2026). A past year's file is not fetched again; the current year's always is.

data/nn_kazalo.jsonl (one row per ELI, sorted): eli, vrsta (official type: odluka, rješenje, pravilnik,
ostalo, zakon, uredba, naredba, ...), podvrsta (empty in every year fetched), status (cjeloviti akt,
izmjene, dopune, izmjene i dopune, ukidanje, ispravak, or several joined by ', '), donositelj (issuer
as printed), naziv, izdanje ("NN 40/2000"), broj (act number as printed), url, kazalo_year. A few ELIs
keep a suffix (2000/13/156a, 1993/118/1771/1); '' stands for the Kazalo's '-'.
"""
from __future__ import annotations

import datetime
import html as htmllib
import json
import re
import sys
import urllib.error
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nn  # noqa: E402

KDIR = nn.RAW / "kazalo"
OUT = nn.ROOT / "data" / "nn_kazalo.jsonl"
DIFF = nn.ROOT / "data" / "kazalo_diff.json"
INDEX = nn.ROOT / "data" / "nn_index.jsonl"
FIRST_YEAR = 1990

# Kazalo column (start of its header, e.g. "Podvrsta dokumenta (ako je dokument razvrstan u vrstu
# ostalo)", "Cjeloviti dokument/izmjene/dopune/ukinut") -> key in data/nn_kazalo.jsonl
COLS = [("Izdanje", "izdanje"), ("Broj dokumenta", "broj"), ("Naziv", "naziv"), ("Vrsta", "vrsta"),
        ("Podvrsta", "podvrsta"), ("Cjeloviti", "status"), ("Donositelj", "donositelj"), ("Poveznica", "url")]


def col_key(header: str) -> str:
    h = header.strip()
    return next((k for prefix, k in COLS if h.startswith(prefix)), h)


def url(year: int) -> str:
    return f"{nn.BASE}/get_index_file.aspx?year={int(year)}&type=csv"


def path(year: int) -> Path:
    return KDIR / f"kazalo_{int(year)}.tsv"


def looks_ok(body: bytes) -> bool:
    head = body[:2000].decode("utf-8-sig", "replace")
    return "\t" in head and "Izdanje" in head.split("\n", 1)[0]


def fetch(y0: int, y1: int) -> None:
    if nn.OFFLINE:
        sys.exit("fetch is live: unset NN_OFFLINE (and only inside a fetch-* task)")
    nn.RETRIES = 0   # a refusal or rate limit stops the run; nothing is retried
    KDIR.mkdir(parents=True, exist_ok=True)
    this_year = datetime.date.today().year
    n_req = 0
    for y in range(y0, y1 + 1):
        p = path(y)
        if p.exists() and y < this_year:
            print(y, "cached", p.stat().st_size, "bytes", flush=True)
            continue
        try:
            body = nn._request(url(y))
        except urllib.error.HTTPError as e:
            n_req += 1
            if e.code == 404:   # no file for that year (7 years on 2026-12-16): note it, go on
                try:
                    detail = e.read()[:160]
                except Exception:
                    detail = b""
                print(y, "HTTP 404: no Kazalo file", detail, flush=True)
                continue
            sys.exit(f"STOP: {y}: HTTP {e.code} {e.reason}; {n_req} requests made")
        except Exception as e:  # network error: stop, do not retry
            sys.exit(f"STOP: {y}: {type(e).__name__}: {e}; {n_req + 1} requests made")
        n_req += 1
        if not looks_ok(body):
            sys.exit(f"STOP: {y}: not a Kazalo file ({len(body)} bytes): {body[:200]!r}")
        tmp = p.with_name(p.name + ".part")
        tmp.write_bytes(body)
        tmp.replace(p)
        print(y, "fetched", len(body), "bytes", flush=True)
    print("requests:", n_req)


ELI_RX = re.compile(r"eli/sluzbeni/(\d{4})/(\d+)/(\d+)([A-Za-z]?(?:/\d+)?)")


def kazalo_eli(link: str) -> str:
    """'YYYY/issue/act' like nn.norm_eli, but a few Kazalo links carry a suffix that is
    kept: 2000/13/156a, 2000/40/902a, 1993/118/1771/1. '' if the link has no ELI."""
    m = ELI_RX.search(link)
    return f"{m.group(1)}/{int(m.group(2))}/{int(m.group(3))}{m.group(4)}" if m else ""


def key(eli: str) -> tuple:
    y, i, a = eli.split("/", 2)
    m = re.match(r"(\d+)(.*)", a)
    return int(y), int(i), int(m.group(1)), m.group(2)


def plain(eli: str) -> bool:
    """True for the usual all-numeric ELI that data/nn_index.jsonl and its readers expect."""
    return re.fullmatch(r"\d{4}/\d+/\d+", eli) is not None


def read_year(year: int) -> list[dict]:
    """Rows of one year's Kazalo; '-' becomes ''; 'eli' is YYYY/issue/act or '' if the link has none."""
    text = path(year).read_bytes().decode("utf-8-sig")
    lines = [ln.rstrip("\r") for ln in text.split("\n")]
    header = lines[0].split("\t")
    keys = [col_key(h) for h in header]
    rows = []
    for ln in lines[1:]:
        if not ln.strip():
            continue
        vals = ln.split("\t")
        if len(vals) != len(keys):
            raise ValueError(f"{year}: {len(vals)} fields, expected {len(keys)}: {ln[:200]!r}")
        r = {k: ("" if v.strip() == "-" else v.strip()) for k, v in zip(keys, vals)}
        r["eli"] = kazalo_eli(r.get("url", ""))
        r["kazalo_year"] = year
        rows.append(r)
    return rows


def years_cached() -> list[int]:
    return sorted(int(p.stem.split("_")[1]) for p in KDIR.glob("kazalo_*.tsv"))


def build() -> None:
    order = ["eli", "vrsta", "podvrsta", "status", "donositelj", "naziv", "izdanje", "broj", "url", "kazalo_year"]
    rows, no_eli, dup = [], [], Counter()
    seen = {}
    for y in years_cached():
        for r in read_year(y):
            if not r["eli"]:
                no_eli.append(r)
                continue
            if r["eli"] in seen:
                dup[r["eli"]] += 1
                if seen[r["eli"]] != {k: r.get(k, "") for k in order}:
                    print("duplicate ELI with different data:", r["eli"])
                continue
            seen[r["eli"]] = {k: r.get(k, "") for k in order}
            rows.append(seen[r["eli"]])
    rows.sort(key=lambda r: key(r["eli"]))
    with OUT.open("w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{OUT.relative_to(nn.ROOT)}: {len(rows)} ELIs from {len(years_cached())} years;"
          f" rows without an ELI link: {len(no_eli)}; duplicate rows: {sum(dup.values())}")
    for r in no_eli[:20]:
        print("   no ELI:", r.get("izdanje"), r.get("broj"), r.get("naziv", "")[:90])


def load_jsonl(p: Path) -> dict[str, dict]:
    out = {}
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            out[r["eli"]] = r
    return out


def diff() -> dict:
    kaz, idx = load_jsonl(OUT), load_jsonl(INDEX)
    ky = years_cached()
    only_k = sorted((e for e in kaz if e not in idx), key=key)
    only_i = sorted((e for e in idx if e not in kaz and key(e)[0] in ky), key=key)
    per_year = defaultdict(lambda: {"kazalo": 0, "index": 0, "only_kazalo": 0, "only_index": 0})
    for e in kaz:
        per_year[key(e)[0]]["kazalo"] += 1
    for e in idx:
        if key(e)[0] in ky:
            per_year[key(e)[0]]["index"] += 1
    for e in only_k:
        per_year[key(e)[0]]["only_kazalo"] += 1
    for e in only_i:
        per_year[key(e)[0]]["only_index"] += 1
    out = {
        "made": datetime.date.today().isoformat(),
        "kazalo_years": ky,
        "kazalo_years_missing": [y for y in range(FIRST_YEAR, datetime.date.today().year + 1) if y not in ky],
        "totals": {"kazalo": len(kaz), "index_in_those_years": sum(1 for e in idx if key(e)[0] in ky),
                   "only_kazalo": len(only_k), "only_index": len(only_i)},
        "per_year": {str(y): per_year[y] for y in sorted(per_year)},
        "only_kazalo": [{k: kaz[e][k] for k in ("eli", "vrsta", "status", "donositelj", "naziv")} for e in only_k],
        "only_index": [{"eli": e, "title": idx[e].get("title", "")} for e in only_i],
    }
    DIFF.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    t = out["totals"]
    print(f"Kazalo {t['kazalo']} ELIs in {len(ky)} years (missing years: {out['kazalo_years_missing']});"
          f" index {t['index_in_those_years']} in the same years;"
          f" only in Kazalo {t['only_kazalo']}; only in index {t['only_index']} -> {DIFF.relative_to(nn.ROOT)}")
    for y, c in out["per_year"].items():
        if c["only_kazalo"] or c["only_index"]:
            print("  ", y, c)
    return out


def clean_title(s: str) -> str:   # as ingest/index.py cleans a listing label
    return re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def fetch_act(eli: str, with_md: bool) -> dict:
    """HTML (and ELI JSON-LD) of one act through ingest/nn.py; stops the run on a refusal."""
    res = {"eli": eli}
    page = nn._cache_path(nn.eli_url(eli) + "/hrv/html", ".html")
    was = page.exists()
    try:
        h = nn.html(eli)
    except urllib.error.HTTPError as e:
        if e.code != 404:
            sys.exit(f"STOP: {eli}: HTTP {e.code} {e.reason}")
        res["html"] = "HTTP 404"
        return res
    except Exception as e:
        sys.exit(f"STOP: {eli}: {type(e).__name__}: {e}")
    res["html"] = ("cached before" if was else "fetched") if page.exists() else "no text yet, not cached"
    t = re.search(r"<title>(.*?)</title>", h, re.S)
    res["page_title"] = clean_title(re.sub(r"^.*?-\s*", "", t.group(1))) if t else ""
    if with_md and page.exists():
        try:
            md = nn.metadata(eli)
            res["jsonld"] = "yes" if md.get("source") != "html" else "none (404)"
        except urllib.error.HTTPError as e:
            sys.exit(f"STOP: {eli} json-ld: HTTP {e.code} {e.reason}")
    return res


def fill(new_since: int | None, only_new: bool = False) -> None:
    """Index (append to data/nn_index.jsonl) and fetch the acts only the Kazalo lists; with
    --new-since N also fetch the index rows from line N on (e.g. after an index.py refresh),
    following ingest/fetch_bylaws.py: laws, bylaws and USRH decisions only. --only-new skips
    the Kazalo part (its earlier results in data/kazalo_fill.json are kept)."""
    if nn.OFFLINE:
        sys.exit("fill is live: unset NN_OFFLINE (and only inside a fetch-* task)")
    from fetch_bylaws import kind
    nn.RETRIES = 0
    d = json.loads(DIFF.read_text(encoding="utf-8"))
    idx = load_jsonl(INDEX)
    p = nn.ROOT / "data" / "kazalo_fill.json"
    log = {"made": datetime.date.today().isoformat(), "kazalo_only": [], "new_index_rows": []}
    if only_new and p.exists():
        log["kazalo_only"] = json.loads(p.read_text(encoding="utf-8")).get("kazalo_only", [])
    added = []
    for r in ([] if only_new else d["only_kazalo"]):
        eli = r["eli"]
        res = fetch_act(eli, key(eli)[0] >= 2015)
        res["kazalo_title"] = r["naziv"]
        ok = res["html"] in ("fetched", "cached before")
        if eli in idx:
            res["index"] = "already indexed"
        elif not plain(eli):
            res["index"] = "not indexed: act number with a suffix (readers of nn_index.jsonl expect digits)"
        elif not ok:
            res["index"] = "not indexed: no text at NN"
        else:
            row = {"eli": eli, "title": clean_title(r["naziv"]) or res["page_title"]}
            added.append(row)
            idx[eli] = row
            res["index"] = "added"
        log["kazalo_only"].append(res)
        print(res, flush=True)
    if added:
        with INDEX.open("a", encoding="utf-8", newline="\n") as f:
            for row in added:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
    if new_since is not None:
        lines = INDEX.read_text(encoding="utf-8").splitlines()[new_since:]
        for line in lines:
            r = json.loads(line)
            k = kind(r["title"])
            if r["eli"] in {a["eli"] for a in added} or k is None:
                continue
            res = fetch_act(r["eli"], k != "usrh" and key(r["eli"])[0] >= 2015)
            res["kind"] = k
            log["new_index_rows"].append(res)
            print(res, flush=True)
    p.write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(f"indexed {len(added)}; Kazalo-only acts tried {len(log['kazalo_only'])};"
          f" new index rows fetched {len(log['new_index_rows'])} -> {p.relative_to(nn.ROOT)}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "fetch":
        a = [int(x) for x in sys.argv[2:4]]
        fetch(a[0] if a else FIRST_YEAR, a[1] if len(a) > 1 else datetime.date.today().year)
    elif cmd == "build":
        build()
    elif cmd == "diff":
        diff()
    elif cmd == "fill":
        fill(int(sys.argv[sys.argv.index("--new-since") + 1]) if "--new-since" in sys.argv else None,
             "--only-new" in sys.argv)
    else:
        sys.exit(__doc__)
