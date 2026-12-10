import json
import re
import sys
from pathlib import Path

REP = Path(__file__).resolve().parents[2] / "out" / "report"
rx = re.compile(sys.argv[1], re.I)
bylaws = set()
for f in ("final_bylaw_findings.json", "final_scale_findings.json", "final_lawgroup_findings.json"):
    for x in json.loads((REP / f).read_text(encoding="utf-8")):
        t = (x.get("one_line") or "") + " " + (x.get("reason") or "")[:600]
        if rx.search(t):
            bylaws.add(x["bylaw"])
            print(x["key"], x["bylaw"], x.get("severity"), x.get("confidence"), "|", (x.get("one_line") or "")[:150])
print(len(bylaws), "bylaws")
allb = set()
for f in ("final_bylaw_findings.json", "final_scale_findings.json", "final_lawgroup_findings.json"):
    allb |= {x["bylaw"] for x in json.loads((REP / f).read_text(encoding="utf-8"))}
print("distinct bylaws with any confirmed finding:", len(allb))
