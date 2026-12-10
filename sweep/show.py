"""Print an NN act from the local cache (never the network), for reviewers.

  python -I -X utf8 sweep/show.py <eli> [--art N] [--grep TEXT] [--context K]
  python -I -X utf8 sweep/show.py --law <slug> --date YYYY-MM-DD --art N

<eli> like 2016/115/2525.  --art prints one article of the act as published;
--grep prints the blocks that contain TEXT (case-insensitive) with K blocks
around them.  --law/--date prints an article of our consolidated version of a
law in force on that date.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ingest"))
import nn  # noqa: E402
import parse  # noqa: E402


def arg(name: str, default=None):
    a = sys.argv
    return a[a.index(name) + 1] if name in a else default


def main() -> None:
    if "--law" in sys.argv:
        slug, date, art = arg("--law"), arg("--date", "9999"), arg("--art")
        vs = sorted((ROOT / "sweep" / "corpus" / slug / "versions").glob("*.json"))
        c = [f for f in vs if f.stem <= date] or vs[:1]
        v = json.loads(c[-1].read_text(encoding="utf-8"))
        print(f"# {slug} version {c[-1].stem}")
        for a in v["articles"]:
            if art is None or a["num"] == art:
                print(f"Članak {a['num']}." + (f"  [{a['heading']}]" if a.get("heading") else ""))
                for p in a["paras"]:
                    print("   ", p)
        return
    eli = sys.argv[1]
    if not nn._cache_path(nn.eli_url(eli) + "/hrv/html", ".html").exists():
        sys.exit(f"{eli}: not in the local cache (this tool does not fetch)")
    bl = parse.blocks(nn.html(eli))
    art, grep, k = arg("--art"), arg("--grep"), int(arg("--context", "2"))
    if art:
        on = False
        for kind, t in bl:
            if kind == "art":
                m = parse.ART_RE.match(t)
                on = bool(m) and parse.norm_artnum(m.group(1)) == art.lower()
            if on:
                print(f"[{kind}] {t}")
        return
    if grep:
        g = grep.lower()
        hits = [i for i, (_, t) in enumerate(bl) if g in t.lower()]
        shown = set()
        for i in hits:
            for j in range(max(0, i - k), min(len(bl), i + k + 1)):
                if j not in shown:
                    shown.add(j)
                    print(f"{j:5} [{bl[j][0]}] {bl[j][1]}")
            print("-----")
        return
    for i, (kind, t) in enumerate(bl):
        print(f"{i:5} [{kind}] {t}")


if __name__ == "__main__":
    main()
