import json
from pathlib import Path

H = Path(__file__).parent
p = json.loads((H / "adj_prompts_r4.json").read_text(encoding="utf-8"))
NOTE = ("\n\nRelaunch note: an earlier adjudicator for this batch was interrupted when its session ended and wrote no "
        "output file. Its helper scripts may remain in your scratch folder: you may reuse them, but check what they "
        "do before relying on them. Today is 2026-12-08; the NN cache runs to NN 139/2026.")
out = {}
for k, v in p.items():
    out[k] = v.replace("Finish with counts per verdict", NOTE.strip() + "\nFinish with counts per verdict") \
        if "Finish with counts per verdict" in v else v + NOTE
(H / "adj_prompts_relaunch.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(out["Adjudicate law-group G24"])
