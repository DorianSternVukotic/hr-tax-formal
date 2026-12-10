"""Round 7: decode the saved export result (r7_export_raw.txt) into allf_export.md."""
import base64
import json
import re
from pathlib import Path

H = Path(__file__).parent
arr = json.loads((H / "r7_export_raw.txt").read_text(encoding="utf-8"))
inner = json.loads(arr[1]["text"])
d = inner["data"]
b = next(v for v in d.values() if isinstance(v, str) and len(v) > 10000)
md = base64.b64decode(b).decode("utf-8")
(H / "allf_export.md").write_text(md, encoding="utf-8")
print(len(md))
for line in md.splitlines():
    if line.startswith("#") or (line and not line.startswith("|") and len(line) < 1500 and not line.startswith("---")):
        print(line[:400])
