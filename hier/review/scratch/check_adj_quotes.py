"""Check the quotes of adjudicated findings against the batch texts and the NN cache.

usage: python -I -X utf8 hier/review/scratch/check_adj_quotes.py G140 G141 ...   (NN_OFFLINE=1)
For each row of out_<G>.json with verdict CONFIRMED (or all rows with --all) it checks bylaw_quote and law_quote.
A quote passes if every fragment (split on '…' or '...') is found, after normalising whitespace, quotes and dashes,
in the batch's text files or in the NN text of any ELI named in the row.
"""
import glob, html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, ROOT)
from ingest import nn  # noqa: E402

ELI = re.compile(r"\b(19|20)\d\d/\d{1,3}/\d{1,4}\b")


def norm(s):
    s = html.unescape(s or "")
    s = re.sub(r"<[^>]+>", " ", s)
    s = s.replace(" ", " ").replace("­", "")
    for a, b in (("»", '"'), ("«", '"'), ("„", '"'), ("“", '"'), ("”", '"'), ("’", "'"), ("‘", "'"),
                 ("–", "-"), ("—", "-"), ("‑", "-")):
        s = s.replace(a, b)
    s = re.sub(r"\s+", " ", s)
    return s.strip().lower()


_cache = {}


def nn_text(eli):
    if eli not in _cache:
        try:
            _cache[eli] = norm(nn.html(eli))
        except Exception:
            _cache[eli] = ""
    return _cache[eli]


def frags(q):
    parts = re.split(r"…|\.\.\.|\[\.\.\.\]|\[…\]| / ", q or "")
    return [norm(p).strip(' "\'') for p in parts if len(norm(p).strip(' "\'')) >= 12]


def check(q, texts, elis):
    fs = frags(q)
    if not fs:
        return "empty"
    pool = texts + [nn_text(e) for e in elis]
    return "ok" if all(any(f in t for t in pool) for f in fs) else "MISS"


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    allrows = "--all" in sys.argv
    tot = {"ok": 0, "MISS": 0, "empty": 0}
    misses = []
    for g in args:
        bdir = os.path.join(ROOT, "hier/review/lawgroup", g)
        texts = [norm(open(f, encoding="utf-8", errors="ignore").read())
                 for f in glob.glob(os.path.join(bdir, "**/*.txt"), recursive=True)]
        out = json.load(open(os.path.join(ROOT, "hier/review/lawgroup_adjudicate", f"out_{g}.json"), encoding="utf-8"))
        for r in out:
            if not allrows and r.get("verdict") != "CONFIRMED":
                continue
            elis = {m.group(0) for m in ELI.finditer(json.dumps(r, ensure_ascii=False))}
            if r.get("bylaw"):
                elis.add(r["bylaw"])
            for fld in ("bylaw_quote", "law_quote"):
                res = check(r.get(fld), texts, sorted(elis))
                tot[res] += 1
                if res == "MISS":
                    misses.append((r.get("key"), fld, (r.get(fld) or "")[:160]))
    print(json.dumps(tot))
    for m in misses:
        print("MISS", *m)


if __name__ == "__main__":
    main()
