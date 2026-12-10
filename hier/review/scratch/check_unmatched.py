import json
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
raw = {}
for f in sorted((HERE / "lawgroup_out").glob("G*.json")):
    for k, x in enumerate(json.loads(f.read_text(encoding="utf-8"))):
        raw[f"{f.stem}-{k:02d}"] = x
for k in ["G10-22", "G03-03", "G06-27", "G06-19", "G14-15", "G09-10", "G09-12", "G15-19", "G12-09"]:
    x = raw[k]
    print(k, x.get("bylaw"), x.get("severity"), x.get("confidence"), "|", str(x.get("bylaw_provision"))[:50], "|",
          (x.get("one_line") or "")[:120])
print("---search")
for k, x in raw.items():
    t = json.dumps(x, ensure_ascii=False).lower()
    b = x.get("bylaw")
    if (b in ("2024/153/2540", "2024/150/2462", "2024/35/553") and ("nias" in t or "papir" in t or "elektroni" in t)) \
            or (b == "2026/56/700" and "eu" in t) or b in ("2023/45/782", "2024/21/345", "2020/13/223"):
        print(k, b, x.get("category"), x.get("severity"), x.get("confidence"), "|", str(x.get("bylaw_provision"))[:40],
              "|", (x.get("one_line") or x.get("explanation") or "")[:130])
# medium/pitanje overall: how many, by batch
from collections import Counter
print(Counter(k[:3] for k, x in raw.items() if x.get("severity") == "medium" and x.get("confidence") == "pitanje"))
