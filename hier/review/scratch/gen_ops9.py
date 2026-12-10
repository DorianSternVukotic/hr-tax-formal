"""Round 9: build update ops for the 114 new rows, anchored by predecessor row ids (search reads at rev 89).
Writes ops9_<sev>.json."""
import json
from pathlib import Path

H = Path(__file__).parent
P = "me2ay5kkxac"
ANCH = {
    "G55-17": ".241417", "R282": ".1860", "R217": ".3298", "G16-06": ".4012", "R057": ".5232", "R030": ".8215",
    "R141": ".9345",
    "G17-20": ".14487", "G47-11": ".222789", "G31-26": ".189566", "G32-00": ".205141", "S05-26": ".16051",
    "G10-04": ".19769",
    "G48-00": ".224001", "G14-04": ".23284", "G45-13": ".226347", "G59-15": ".258646", "G59-00": ".258938",
    "S05-01": ".25449", "G25-18": ".189900", "G09-08": ".26034", "S09-06": ".26265", "G34-06": ".208720",
    "G31-03": ".193208", "G24-00": ".193824", "S17-00": ".30121", "G22-11": ".194831", "G50-04": ".228158",
    "G22-02": ".195440", "G53-00": ".229735",
    "G12-01": ".43203",
    "G41-11": ".215442", "R274": ".49486", "R244": ".50912", "R218": ".52918",
    "G39-02": ".215811", "G32-12": ".216113", "G29-12": ".71091", "S02-00": ".77022", "S12-05": ".79726",
    "S08-02": ".80903",
    "(header)": ".84342", "S20-01": ".85650", "S22-04": ".89114", "G58-04": ".250499", "G56-07": ".244783",
    "S04-07": ".91700", "S18-17": ".92610", "G53-11": ".235635", "S05-03": ".93323", "S03-18": ".93837",
    "S04-10": ".94459", "G55-02": ".245105",
    "S15-01": ".101245", "S17-03": ".104887", "G09-00": ".110481", "G50-01": ".238881",
    "G36-03": ".218424",
    "S27-09": ".120722", "S15-24": ".140954", "S33-12": ".158372",
}
plan = json.loads((H / "allf9_plan.json").read_text(encoding="utf-8"))


def cell(t):
    para = {"type": "paragraph"}
    if t:
        para["content"] = [{"type": "text", "text": t}]
    return {"type": "cell", "content": [para]}


by = {}
n = 0
for g in plan:
    rid = ANCH[g["after_key"]]
    assert all(len(r) == 5 for r in g["rows"])
    op = {"op": "insert", "target": {"kind": "blocks", "ids": [P + rid]}, "side": "after",
          "source": {"as": "blocks", "from": {"kind": "inline", "content": [
              {"type": "row", "content": [cell(c) for c in r]} for r in g["rows"]]}}}
    by.setdefault(g["sev"], []).append(op)
    n += len(g["rows"])
for s, ops in by.items():
    (H / f"ops9_{s}.json").write_text(json.dumps({"ops": ops}, ensure_ascii=False, separators=(",", ":")),
                                      encoding="utf-8")
    print(s, len(ops), sum(len(o["source"]["from"]["content"]) for o in ops))
print("rows", n)
