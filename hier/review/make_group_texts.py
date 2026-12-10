"""Inputs for the law-grouped review: hier/review/lawgroup/<batch>/ holds each law ONCE at the batch root
(law_<slug>_today_UNVERIFIED.txt, law_<slug>_acts.txt, law_<slug>_SHAKY.txt) and one folder per bylaw (bylaw_as_published.txt,
bylaw_consolidated_UNVERIFIED.txt if amended), plus ustav_excerpt.txt. The at-bylaw-date law texts are dropped:
the review is of bylaws in force, against the law today (reviewers rebuild an older version from NN when needed).
Built with make_pilot_texts.py, then de-duplicated.
Usage: NN_OFFLINE=1 python -I -X utf8 hier/review/make_group_texts.py [G01 G02 ...]   (default: batches not built)
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
rows = {r["eli"]: r for r in json.loads((HERE / "lawgroup_bylaws.json").read_text(encoding="utf-8"))}
batches = json.loads((HERE / "lawgroup_batches.json").read_text(encoding="utf-8"))
want = sys.argv[1:] or [b for b in batches if not (HERE / "lawgroup" / b).exists()]
tmp = HERE / "scratch" / "lawgroup_tmp"
tmp.mkdir(parents=True, exist_ok=True)
for bid in want:
    out = HERE / "lawgroup" / bid
    lst = tmp / f"{bid}.json"
    lst.write_text(json.dumps([rows[e] for e in batches[bid]["elis"]], ensure_ascii=False), encoding="utf-8")
    env = dict(os.environ, NN_OFFLINE="1")
    subprocess.run([sys.executable, "-I", "-X", "utf8", str(HERE / "make_pilot_texts.py"), str(lst), str(out)],
                   check=True, env=env, cwd=ROOT, stdout=subprocess.DEVNULL)
    for d in [p for p in out.iterdir() if p.is_dir()]:
        for f in d.glob("law_*"):
            if "_at_bylaw_date_" in f.name:
                f.unlink()
            elif (out / f.name).exists():
                f.unlink()
            else:
                shutil.move(str(f), str(out / f.name))
    size = sum(f.stat().st_size for f in out.rglob("*.txt"))
    laws = sorted(f.name for f in out.glob("law_*_today_UNVERIFIED.txt"))
    print(bid, len(batches[bid]["elis"]), "bylaws,", len(laws), "law texts,", f"{size // 1000} kB")
    # where our consolidated law text may be wrong (failed/unparsed amendments, unmerged acts)
    subprocess.run([sys.executable, "-I", "-X", "utf8", str(HERE / "make_shaky.py"), bid], check=True, cwd=ROOT)
