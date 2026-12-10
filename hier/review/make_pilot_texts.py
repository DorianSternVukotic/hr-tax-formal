"""Write plain-text inputs for the semantic pilot: bylaw (as published + consolidated),
authorising laws (our consolidated text in force on the bylaw date and today, plus the
list of NN acts of the law found by title), and Ustav excerpts."""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "ingest"), str(ROOT / "hier"), str(ROOT / "sweep")]
import common as C, nn, parse
from build_all import law_rx

def act_txt(act):
    out = []
    for a in act["articles"]:
        out.append(f"\nČlanak {a['num']}." + (f" [{a.get('heading')}]" if a.get("heading") else ""))
        out += a["paras"]
    return "\n".join(out)

# usage: make_pilot_texts.py [list.json] [outdir]   (defaults: the pilot)
LIST = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "hier/review/pilot_bylaws.json"
OUTD = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "hier/review/pilot"
OUTD.mkdir(parents=True, exist_ok=True)
pilot = json.loads(LIST.read_text(encoding="utf-8"))
laws = {l["slug"]: l for l in C.load_laws()}
idx = [json.loads(l) for l in (ROOT / "data/nn_index.jsonl").read_text(encoding="utf-8").splitlines()]
for r in idx:
    r["title"] = r["title"].replace("­", "")
ust = parse.parse_act(nn.html("2010/85/2422"), "2010/85/2422")
keep = {"3", "5", "14", "16", "18", "19", "29", "34", "35", "36", "37", "38", "48", "49", "50", "54", "55", "56", "57", "58", "59", "60", "61", "62", "63", "64", "65", "66", "67", "68", "69", "70", "88", "89", "90", "112", "113", "114", "115", "116", "117", "118", "119", "120", "121", "122", "123", "124", "125", "126", "127", "128", "129", "130", "131", "132", "133", "134", "135", "136", "137", "138", "139", "140", "141"}
(OUTD / "ustav_excerpt.txt").write_text("USTAV REPUBLIKE HRVATSKE (pročišćeni tekst NN 85/10, uz izmjene 5/14) - izvadak\n" +
    act_txt({"articles": [a for a in ust["articles"] if a["num"] in keep]}), encoding="utf-8")
for p in pilot:
    d = OUTD / p["eli"].replace("/", "_")
    d.mkdir(parents=True, exist_ok=True)
    h = nn.html(p["eli"])
    bl = parse.blocks(h)
    head = "\n".join(t for k, t in bl[:6] if k in ("title", "text"))
    (d / "bylaw_as_published.txt").write_text(f"{p['title']}\nNN ELI {p['eli']}, objavljeno {p['published']}, donositelj: {p['issuer']}\n\n{head}\n" + act_txt(parse.parse_act(h, p["eli"])), encoding="utf-8")
    vs = sorted((ROOT / "hier/bylaw_corpus" / p["eli"].replace("/", "_") / "versions").glob("*.json"))
    if len(vs) > 1:
        v = json.loads(vs[-1].read_text(encoding="utf-8"))
        (d / "bylaw_consolidated_UNVERIFIED.txt").write_text(f"Our automatic consolidation as of {vs[-1].stem}; may be wrong. Amending acts: see catalogue.\n" + act_txt(v), encoding="utf-8")
    for b in p["basis"]:
        s = b.get("law_slug")
        if not s or s not in laws:
            continue
        L = laws[s]
        rx = law_rx(L)
        fam = [r for r in idx if r["title"].lower().startswith(("zakon", "uredba", "ispravak", "odluka ustavnog", "rješenje ustavnog"))
               and rx.search(r["title"])]
        # plus the acts our catalogue attached by citation (renamed laws, misspelt titles)
        have = {r["eli"] for r in fam}
        byeli = {r["eli"]: r for r in idx}
        fam += [byeli[e] for e in [L["base"]] + list(L.get("pt") or []) + list(L.get("amendments") or [])
                if e in byeli and e not in have]
        fam.sort(key=lambda r: tuple(int(x) for x in r["eli"].split("/")))
        lines = [f"{L['title']} (slug {s}); acts in NN whose title names this law (base, amendments, corrections, USRH decisions):"]
        lines += [f"  {r['eli']}  {r['title']}" for r in fam]
        lines += ["NOTE: laws are also amended inside other laws (transitional provisions of another act), "
                  "and Constitutional Court decisions are titled only by case number. Search the cache when in doubt."]
        for date, tag in ((p["published"], "at_bylaw_date"), (C.TODAY, "today")):
            t = C.law_text(s, date)
            if t:
                (d / f"law_{s}_{tag}_UNVERIFIED.txt").write_text(
                    f"Our consolidated text of {L['title']} in force on {t['version']} (for {tag}). May miss amendments; verify against NN acts listed in law_{s}_acts.txt.\n" + act_txt(t), encoding="utf-8")
        (d / f"law_{s}_acts.txt").write_text("\n".join(lines), encoding="utf-8")
    print(p["eli"], len(list(d.iterdir())))
