"""Warn reviewers where our consolidated law text cannot be trusted.

For each law_<slug>_today_UNVERIFIED.txt in a batch folder, write law_<slug>_SHAKY.txt listing
  1. amending instructions the consolidator could not apply (status failed / unparsed in
     sweep/corpus/<slug>/log.json), grouped by article, with the amending act and the instruction text;
  2. amending acts in law_<slug>_acts.txt (after the base act) that were never merged (not in sources.json).
Rounds 3-4 showed what this misses: e.g. 2024/36/577 "članci 6. do 12. brišu se" was unparsed, so our text of the
Zakon o financiranju vodnoga gospodarstva still showed seven deleted articles.
Usage: python -I -X utf8 hier/review/make_shaky.py G32 G33 ...
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CORPUS = ROOT / "sweep" / "corpus"
AMEND = re.compile(r"^(Zakon|Uredba) o (izmjen|dopun|izmjeni|dopuni)", re.I)


def arts_in(text: str) -> list[str]:
    m = re.search(r"čla(?:nak|nka|nku|nci|naka|ncima)\s+(\d+\.?[a-z]?)(?:\.?\s*(?:do|i|-|–)\s*(\d+\.?[a-z]?))?", text)
    if not m:
        return ["?"]
    a = m.group(1).rstrip(".")
    return [f"{a}–{m.group(2).rstrip('.')}" if m.group(2) else a]


def shaky(slug: str, acts_file: Path) -> str:
    d = CORPUS / slug
    log = json.loads((d / "log.json").read_text(encoding="utf-8")) if (d / "log.json").exists() else []
    src = {s.get("eli") for s in json.loads((d / "sources.json").read_text(encoding="utf-8"))} if (d / "sources.json").exists() else set()
    by_art = defaultdict(list)
    for r in log:
        if r.get("status") not in ("failed", "unparsed"):
            continue
        art = str((r.get("loc") or [None])[0] or arts_in(r.get("text") or "")[0])
        by_art[art].append(f"    {r.get('amend')} čl. {r.get('amend_art')} (from {r.get('eff')}), {r['status']}: {(r.get('text') or '')[:220]}")
    lines = [f"Where our consolidated text of this law may be wrong (slug {slug}).",
             "Before relying on an article listed here, rebuild its wording from the NN acts (nn.html(eli)).", ""]
    if by_art:
        lines.append("1. Amending instructions our consolidation could not apply, by article of the law:")
        key = lambda a: (int(re.match(r"\d+", a).group()) if re.match(r"\d+", a) else 10**6, a)
        for a in sorted(by_art, key=key):
            lines.append(f"  čl. {a}:")
            lines += by_art[a]
    else:
        lines.append("1. No failed or unparsed amending instructions in the consolidation log.")
    base = None
    missing = []
    if acts_file.exists():
        for ln in acts_file.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s+(\d{4}/\d+/\d+)\s+(.*)", ln)
            if not m:
                continue
            eli, title = m.groups()
            if base is None and not AMEND.match(title) and title.lower().startswith(("zakon", "uredba")):
                base = eli
            elif base and AMEND.match(title) and eli not in src:
                missing.append(f"  {eli}  {title}")
    lines.append("")
    lines.append("2. Amending acts never merged into our text:" if missing else "2. Every amending act named in the acts list was merged.")
    lines += missing
    lines.append("")
    lines.append("Not covered: amendments made inside other laws, and Constitutional Court decisions. Search the cache.")
    return "\n".join(lines) + "\n"


def main(batches: list[str]) -> None:
    for b in batches:
        out = HERE / "lawgroup" / b
        for f in sorted(out.glob("law_*_today_UNVERIFIED.txt")):
            slug = f.name[len("law_"):-len("_today_UNVERIFIED.txt")]
            txt = shaky(slug, out / f"law_{slug}_acts.txt")
            (out / f"law_{slug}_SHAKY.txt").write_text(txt, encoding="utf-8")
            n = txt.count("\n    ")
            print(b, slug, f"{n} shaky instructions", "| unmerged acts" if "never merged into" in txt else "")


if __name__ == "__main__":
    main(sys.argv[1:])
