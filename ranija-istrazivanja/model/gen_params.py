"""Generate lean/HrTax/Model/Params.lean: the numeric parameters of the
household model (income tax + employee contributions), each extracted from
the consolidated statute text by a pattern, embedded with the paragraph it
comes from, and tied to it by a kernel-checked provenance theorem:

    contains <source paragraph> <literal> = true  ∧  parseDec <literal> s = some <value>

So a parameter cannot drift from the text it cites without the build failing.

Usage: python -I -X utf8 ranija-istrazivanja/model/gen_params.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "ranija-istrazivanja" / "lean" / "HrTax" / "Model" / "Params.lean"
ACT = {"zpd": ("Zakon o porezu na dohodak", "2016/115/2525"),
       "doprinosi": ("Zakon o doprinosima", "2008/84/2716")}
CHILD = ["Prvo", "Drugo", "Treće", "Četvrto", "Peto", "Šesto", "Sedmo", "Osmo", "Deveto"]
EUR = r"(\d{1,3}(?:\.\d{3})*,\d\d|\d+,\d\d)"

# (field, act, article, stavak or None, regex with one group, scale, occurrence)
SPEC = [
    ("osnovni", "zpd", "14", "1", r"odbitak u visini " + EUR + " eura", 2, 0),
    ("kDep", "zpd", "14", "3", r"Uzdržavani članovi uže obitelji \| (\d,\d)", 1, 0),
    *[(f"kChild{k + 1}", "zpd", "14", "3", rf"{w} uzdržavano dijete \| (\d,\d)", 1, 0) for k, w in enumerate(CHILD)],
    ("kInv", "zpd", "14", "3", r"svakog uzdržavanog djeteta \| (\d,\d)", 1, 0),
    ("kInv100", "zpd", "14", "3", r"r\. br\. 12\. \| (\d,\d)", 1, 0),
    ("annualBand", "zpd", "19", None, r"do visine " + EUR + " eura", 2, 0),
    ("monthlyBand", "zpd", "24", "3", r"do visine " + EUR + " eura", 2, 0),
    ("defLow", "zpd", "19a", "5", r"stopa od (\d+(?:,\d+)?) %", 2, 0),
    ("defHigh", "zpd", "19a", "5", r"eura i (\d+(?:,\d+)?) %", 2, 0),
    ("youthFull", "zpd", "46", "2", r"do (\d+) godina života", 0, 0),
    ("youthHalfFrom", "zpd", "46", "2", r"od (\d+) do \d+ godina života", 0, 0),
    ("youthHalfTo", "zpd", "46", "2", r"od \d+ do (\d+) godina života", 0, 0),
    ("youthHalfShare", "zpd", "46", "2", r"za (\d+)% razmjernog", 2, 1),
    ("pensOnly1", "doprinosi", "13", "1", r"obračunava po stopi od (\d+(?:,\d+)?)%", 2, 0),
    ("pens1", "doprinosi", "13", "1", r"obračunava po stopi od (\d+(?:,\d+)?)%", 2, 1),
    ("pens2", "doprinosi", "17", "1", r"obračunava po stopi od (\d+(?:,\d+)?)%", 2, 0),
    ("health", "doprinosi", "14", "1", r"obračunava po stopi od (\d+(?:,\d+)?)%", 2, 0),
    ("reliefFlat", "doprinosi", "21a", "1", r"umanjuje se za " + EUR + " eura", 2, 0),
    ("reliefLow", "doprinosi", "21a", "1", r"do " + EUR + " eura uključujući", 2, 0),
    ("reliefHigh", "doprinosi", "21a", "2", r"do " + EUR + " eura umanjuje", 2, 0),
    ("reliefSlope", "doprinosi", "21a", "2", r"(\d,\d)x\(", 1, 0),
]
WORDS = [("depLimitMult", "zpd", "17", "1", "šesterostruki", 6)]
DATES = {"y2024": ("2024-01-01", "2024-01-01"), "y2025": ("2025-01-01", "2025-01-01")}

srcs: dict[str, str] = {}


def lit(s: str) -> str:
    return "txt! \"" + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + "\""


def ident(*p: str) -> str:
    return "_".join(re.sub(r"[^A-Za-z0-9]", "_", x) for x in p)


def stavak(paras: list[str], st: str | None) -> list[str]:
    if st is None:
        return paras
    out, on = [], False
    for p in paras:
        m = re.match(r"^\((\d+)\)", p)
        if m:
            on = m.group(1) == st
        if on:
            out.append(p)
    return out


def source(act: str, date: str, art: str, st: str | None) -> tuple[str, list[str]]:
    d = json.loads((ROOT / "corpus" / act / "versions" / f"{date}.json").read_text(encoding="utf-8"))
    a = next(x for x in d["articles"] if x["num"] == art)
    ps = stavak(a["paras"], st)
    name = ident("src", act, date, "c" + art, "st" + (st or "0"))
    if name not in srcs:
        title, base = ACT[act]
        where = f"članak {art}." + (f" stavak {st}." if st else "")
        srcs[name] = (f"/-- {title}, {where}, as in force from {date} (consolidated; base NN {base}). -/\n"
                      f"def {name} : List Text := [\n" + ",\n".join("  " + lit(p) for p in ps) + "]\n")
    return name, ps


def to_int(lit_: str, scale: int) -> int:
    s = lit_.replace(".", "")
    ip, _, fp = s.partition(",")
    return int(ip) * 10 ** scale + (int(fp) * 10 ** (scale - len(fp)) if fp else 0)


def main() -> None:
    years = {}
    thms = []
    for y, (zdate, ddate) in DATES.items():
        vals = {}
        for field, act, art, st, rx, scale, occ in SPEC:
            date = zdate if act == "zpd" else ddate
            name, ps = source(act, date, art, st)
            ms = [m for p in ps for m in re.finditer(rx, p)]
            if len(ms) <= occ:
                raise SystemExit(f"{y} {field}: pattern not found in {act} čl. {art} st. {st}")
            lit_ = ms[occ].group(1)
            v = to_int(lit_, scale)
            vals[field] = v
            thms.append(f"theorem prov_{y}_{field} :\n    anyContains {name} ({lit(lit_)}) = true ∧\n"
                        f"    parseDec ({lit(lit_)}) {scale} = some {y}.{field} := by decide +kernel\n")
        for field, act, art, st, word, v in WORDS:
            date = zdate if act == "zpd" else ddate
            name, ps = source(act, date, art, st)
            assert any(word in p for p in ps), (y, field)
            vals[field] = v
            thms.append(f"/-- \"{word}\" = {v}-fold. -/\ntheorem prov_{y}_{field} :\n"
                        f"    anyContains {name} ({lit(word)}) = true ∧ {y}.{field} = {v} := by decide +kernel\n")
        years[y] = vals
    fields = [s[0] for s in SPEC] + [w[0] for w in WORDS]
    out = ["import HrTax.Model.Basic", "",
           "/-!", "# Model parameters, extracted from the statute text",
           "", "Generated by `model/gen_params.py`; do not edit. Each `prov_*` theorem checks, in the",
           "kernel, that the value's literal occurs in the cited paragraph and parses to the value.",
           "Amounts in eurocents, rates in basis points (1 % = 100), coefficients ×10, ages in years.", "-/", "",
           "set_option maxRecDepth 100000", "", "namespace HrTax.Model", "open HrTax", ""]
    out += list(srcs.values())
    for y, vals in years.items():
        out.append(f"/-- Parameters in force from {DATES[y][0]}. -/")
        out.append(f"def {y} : Params where")
        for f in fields:
            out.append(f"  {f} := {vals[f]}")
        out.append("")
    out += thms
    out.append("end HrTax.Model")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(out) + "\n", encoding="utf-8")
    for y, vals in years.items():
        print(y, vals)


if __name__ == "__main__":
    main()
