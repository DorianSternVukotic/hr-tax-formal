"""Cross-check every live finding against zakon.hr's consolidated text.

  python -I -X utf8 crosscheck/zh_all.py [--offline]

zakon.hr is a free private consolidation, kept independently of ours (its
robots.txt allows crawling).  For each law with live findings its current
page is fetched once (crosscheck/fetch.py: robots.txt obeyed, one request per
2.5 s, cached under crosscheck/web/).  Then, per finding with a certificate
spec:

  citing  - does zakon.hr's citing article contain the same faulty words
            (the certificate's needle)?
  target  - does zakon.hr agree about the target (article deleted, stavak or
            točka absent, article absent, labels duplicated)?

Findings without a spec are checked by their evidence quote (citing side
only).  Metadata and register-title findings are about NN's own records and
are skipped.  Writes crosscheck/zakonhr_all.json and crosscheck/ZAKONHR_ALL.md.
"""
from __future__ import annotations

import html as H
import json
import re
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import fetch  # noqa: E402
import zh  # noqa: E402

fetch.CAP = 330
SITEMAP = "https://www.zakon.hr/s/public/sitemap/sitemap-0-0.xml"


def slugify(s: str) -> str:
    s = s.lower().replace("đ", "d")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def norm(s: str) -> str:
    s = H.unescape(s).replace("­", "").replace(" ", " ")
    s = re.sub(r"[»«„“”\"']", "", s)
    s = re.sub(r"\s*([.,;:()–-])\s*", r"\1", s)
    return re.sub(r"\s+", " ", s).strip().lower()


def stavci(body: str, live_only: bool = True) -> list[str]:
    """Stavak labels; a stavak printed as '(n) Brisan.' counts as absent."""
    labs = re.findall(r"(?m)^\((\d+[a-z]?)\)(.*)$", body)
    return [n for n, rest in labs if not (live_only and re.match(r"^\s*(brisan|brisano)\W*$", rest.strip().lower()))]


def main_body(h: str) -> dict[str, str]:
    """The law's own articles.  zakon.hr appends the transitional and final
    articles of each amending act after the main body, numbered from 1 again;
    the main body ends where the numbering falls back."""
    arts: dict[str, str] = {}
    top = 0
    for num, pills, body in zh.articles(h):
        m = re.match(r"(\d+)", num)
        k = int(m.group(1)) if m else 0
        if top >= 10 and k < top - 5:
            break
        top = max(top, k)
        arts.setdefault(num, body)
    return arts


def stavak_text(body: str, n: str) -> str | None:
    parts = re.split(r"(?m)^(?=\(\d+[a-z]?\))", body)
    for p in parts:
        if p.startswith(f"({n})"):
            return p
    return None


def main(offline: bool) -> None:
    findings = [f for f in json.loads((ROOT / "sweep" / "findings.json").read_text(encoding="utf-8"))
                if f.get("live")]
    laws = {l["slug"]: l for l in json.loads((ROOT / "sweep" / "laws.json").read_text(encoding="utf-8"))["laws"]}
    sm = fetch._path(SITEMAP)
    if not sm.exists() and not offline:
        sm = fetch.get(SITEMAP)
    urls = re.findall(r"<loc>(https://www\.zakon\.hr/z/\d+/[^<]+)</loc>", sm.read_text(encoding="utf-8", errors="replace"))
    by_slug: dict[str, str] = {}
    for u in urls:
        by_slug.setdefault(u.rsplit("/", 1)[1], u)
    pages: dict[str, dict | None] = {}
    rows = []
    for f in findings:
        spec = f.get("cert") or {}
        t = spec.get("type")
        if t in ("title_slip", "meta_wrong_link", "meta_missing_link") or f["act"] not in laws:
            continue
        law = laws[f["act"]]
        if f["act"] not in pages:
            url = by_slug.get(slugify(law["title"]))
            if not url:
                import difflib
                m = difflib.get_close_matches(slugify(law["title"]), list(by_slug), n=1, cutoff=0.93)
                if m:
                    url = by_slug[m[0]]
                    print(f"  fuzzy: {law['title'][:70]} -> {m[0]}")
            page = None
            if url and (fetch._path(url).exists() or not offline):
                try:
                    h = fetch.get(url).read_text(encoding="utf-8", errors="replace")
                    arts = main_body(h)
                    upd = re.search(r"ažurirana\s+([\d.]+)[^<]*?NN\s*(\d+/\d+)", H.unescape(h))
                    page = {"url": url, "arts": arts, "all": norm(zh.text(h)),
                            "updated": upd.group(0)[:60] if upd else None}
                except SystemExit as e:
                    page = {"url": url, "error": str(e)}
            pages[f["act"]] = page
        page = pages[f["act"]]
        row = {"id": f["id"], "law": law["title"], "type": t, "where": f.get("where"), "citing": None, "target": None}
        if not page or "arts" not in page:
            row["citing"] = "law not on zakon.hr" if not page else page.get("error")
            rows.append(row)
            continue
        row["url"] = page["url"]
        arts = page["arts"]
        cit = spec.get("citing") or spec.get("where") or {}
        needle = cit.get("needle") or cit.get("match") or spec.get("needle")
        art = (cit.get("art") or "").replace(".", "").lower()
        if needle:
            body = arts.get(art)
            if body is None:
                row["citing"] = "same (other article)" if norm(needle) in page["all"] else "citing article not found"
            else:
                row["citing"] = "same" if norm(needle) in norm(body) else "differs"
        else:
            q = ((f.get("evidence") or {}).get("citing_quote") or "")
            core = norm(q)[:70]
            row["citing"] = ("same" if core and core in page["all"] else "differs") if core else "n/a"
        num = str(spec.get("num") or "").replace(".", "").lower()
        tart = str(spec.get("art") or "").replace(".", "").lower()
        if t == "ref_article_deleted":
            b = arts.get(num)
            row["target"] = ("agrees: absent" if b is None else
                             "agrees: deleted" if re.match(r"^\W*(brisan|brisano)", b.strip().lower()) else "DISAGREES: article has text")
        elif t == "ref_article_absent":
            row["target"] = "agrees: absent" if num not in arts else "DISAGREES: article exists"
        elif t == "ref_stavak_absent":
            b = arts.get(tart)
            row["target"] = ("target article not found" if b is None else
                             ("agrees: stavak " + num + " deleted" if num in stavci(b, False) else "agrees: no stavak " + num)
                             if num not in stavci(b) else "DISAGREES: stavak exists")
        elif t == "ref_point_absent":
            b = arts.get(tart)
            st = spec.get("stavak")
            seg = (stavak_text(b, st) if (b is not None and st and stavci(b)) else b)
            if seg is None:
                row["target"] = "target article/stavak not found"
            else:
                has = re.search(rf"(?m)^{re.escape(num)}\.\s", seg)
                row["target"] = "agrees: no točka " + num if not has else "DISAGREES: točka exists"
        elif t == "dup_label":
            b = arts.get(str(spec.get("art") or "").replace(".", "").lower())
            if b is None:
                row["target"] = "article not found"
            else:
                labs = stavci(b, False)
                row["target"] = "agrees: duplicate" if len(labs) != len(set(labs)) else "DISAGREES: no duplicate"
        rows.append(row)
    (HERE / "zakonhr_all.json").write_text(json.dumps({"rows": rows, "pages": {k: (v or {}).get("updated") for k, v in pages.items()}},
                                                      ensure_ascii=False, indent=1), encoding="utf-8")
    from collections import Counter
    cc = Counter(r["citing"] for r in rows)
    tc = Counter((r["target"] or "n/a").split(":")[0] for r in rows)
    lines = ["# Live findings against zakon.hr", "",
             f"{len(rows)} live findings checked (metadata and register titles excluded); "
             f"{sum(1 for v in pages.values() if v and 'arts' in v)} zakon.hr law pages.", "",
             "Citing side: " + ", ".join(f"{k}: {v}" for k, v in cc.most_common()),
             "", "Target side: " + ", ".join(f"{k}: {v}" for k, v in tc.most_common()), "",
             "| Finding | Law | Where | Citing words on zakon.hr | Target on zakon.hr |", "|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['id']} | {r['law']} | {(r['where'] or '')[:60]} | {r['citing']} | {r['target'] or ''} |")
    (HERE / "ZAKONHR_ALL.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:8]))
    for r in rows:
        if r["citing"] not in ("same", "same (other article)", "n/a") or (r["target"] or "").startswith(("DISAGREES", "target", "article not")):
            print("  CHECK", r["id"], r["law"][:50], "|", (r["where"] or "")[:50], "|", r["citing"], "|", r["target"])


if __name__ == "__main__":
    main("--offline" in sys.argv)
