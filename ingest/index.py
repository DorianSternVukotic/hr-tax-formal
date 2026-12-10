"""Build a title index of the official part of Narodne novine.

One listing request per gazette issue (search.aspx with godina/broj, rpp=200)
returns every act in the issue with its title. Output: data/nn_index.jsonl
with {"eli": "YYYY/issue/act", "title": ...}.

Usage: python -I -X utf8 ingest/index.py 2008 2026
"""
from __future__ import annotations

import html as htmllib
import json
import re
import sys
import urllib.parse as up
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nn  # noqa: E402

OUT = nn.ROOT / "data" / "nn_index.jsonl"
LINK = re.compile(r'<a[^>]+href="[^"]*clanci/sluzbeni/(\d{4})_(\d+)_(\d+)_(\d+)\.html"[^>]*>(.*?)</a>', re.S)


def issue_listing(year: int, issue: int) -> list[dict]:
    q = {"sortiraj": "4", "kategorija": "1", "godina": str(year), "broj": str(issue),
         "rpp": "200", "qtype": "1", "pretraga": "da"}
    h = nn.get(nn.BASE + "/search.aspx?" + up.urlencode(q)).decode("utf-8", "replace")
    seen, out = set(), []
    for y, _month, iss, act, label in LINK.findall(h):
        if int(y) != year or int(iss) != issue:
            continue
        title = re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", " ", label))).strip()
        title = re.sub(r"\s+0$", "", title)
        eid = f"{y}/{int(iss)}/{int(act)}"
        if not title or eid in seen:
            continue
        seen.add(eid)
        out.append({"eli": eid, "title": title})
    return out


def issues_for(year: int) -> list[int]:
    if year >= 2015:
        try:
            return sorted(int(x) for x in nn.editions(year))
        except Exception:
            pass
    return list(range(1, MAX_ISSUE + 1))


MAX_ISSUE = 180


def main(y0: int, y1: int) -> None:
    have = {}
    if OUT.exists():
        for line in OUT.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            have[r["eli"]] = r
    done_issues = {tuple(map(int, e.split("/")[:2])) for e in have}
    with OUT.open("a", encoding="utf-8") as f:
        for year in range(y0, y1 + 1):
            empty_run = 0
            for issue in issues_for(year):
                if (year, issue) in done_issues:
                    continue
                rows = issue_listing(year, issue)
                if not rows:
                    empty_run += 1
                    if year < 2015 and empty_run >= 6:
                        break
                    continue
                empty_run = 0
                for r in rows:
                    if r["eli"] not in have:
                        have[r["eli"]] = r
                        f.write(json.dumps(r, ensure_ascii=False) + "\n")
                f.flush()
            print(year, "done", flush=True)


if __name__ == "__main__":
    if "--max-issue" in sys.argv:
        MAX_ISSUE = int(sys.argv[sys.argv.index("--max-issue") + 1])
    main(int(sys.argv[1]), int(sys.argv[2]))
