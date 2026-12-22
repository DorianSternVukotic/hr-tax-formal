"""Generate ranija-istrazivanja/lean/HrTax/Faults.lean: one decide-checked certificate per verified
finding in audit/findings.json.

Every certificate is a conjunction of Bool claims evaluated by the Lean kernel
on text extracted from the corpus (consolidated versions) or from the amending
acts as published in Narodne novine.  The extracted text is embedded verbatim,
with its provenance (act, NN ELI, version date, article) in the docstring.

Usage: python -I -X utf8 audit/gen_lean_faults.py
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

FINDINGS = json.loads((ROOT / "audit" / "findings.json").read_text(encoding="utf-8"))
OUT = ROOT / "ranija-istrazivanja" / "lean" / "HrTax" / "Faults.lean"
ACT_NAME = {"zpd": "Zakon o porezu na dohodak", "opz": "Opći porezni zakon",
            "zlp": "Zakon o lokalnim porezima", "doprinosi": "Zakon o doprinosima",
            "pausal": "Pravilnik o paušalnom oporezivanju samostalnih djelatnosti"}
ACT_BASE = {"zpd": "2016/115/2525", "opz": "2016/115/2519", "zlp": "2016/115/2524",
            "doprinosi": "2008/84/2716", "pausal": "2020/1/1"}

defs: dict[str, str] = {}
_amending: dict[str, dict] = {}


def lit(s: str) -> str:
    """Lean `Text` literal."""
    return "(txt! " + slit(s) + ")"


def slit(s: str) -> str:
    """Lean `String` literal."""
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", " ") + '"'


def doc(s: str) -> str:
    return "/-- " + s.replace("-/", "- /") + " -/"


def ident(*parts: str) -> str:
    return "_".join(re.sub(r"[^A-Za-z0-9]", "_", p) for p in parts)


def lst(xs: list[str], ind: str = "    ") -> str:
    if not xs:
        return "[]"
    return "[\n" + ",\n".join(ind + lit(x) for x in xs) + "]"


def version(act: str, date: str) -> dict:
    return json.loads((ROOT / "corpus" / act / "versions" / f"{date}.json").read_text(encoding="utf-8"))


def article(act: str, date: str, num: str) -> str:
    """Define the article as consolidated on `date`; return the Lean name."""
    name = ident(act, date, "c" + num)
    if name not in defs:
        a = next(x for x in version(act, date)["articles"] if x["num"] == num)
        defs[name] = (f"{doc(f'{ACT_NAME[act]}, članak {num}., as in force from {date} (consolidated from NN {ACT_BASE[act]} and its amendments).')}\n"
                      f"def {name} : Article where\n  num := {slit(num)}\n  paras := {lst(a['paras'])}\n")
    return name


def article_nums(act: str, date: str) -> str:
    name = ident(act, date, "nums")
    if name not in defs:
        nums = [a["num"] for a in version(act, date)["articles"]]
        defs[name] = (f"{doc(f'Numbers of all articles of {ACT_NAME[act]} in force from {date}.')}\n"
                      f"def {name} : List Text := {lst(nums)}\n")
    return name


def amending(eli: str) -> dict:
    if eli not in _amending:
        _amending[eli] = parse.parse_amending(nn.html(eli), eli)
    return _amending[eli]


def instruction(eli: str, art: str | None, match: str) -> str:
    """Define the amending instruction of article `art` (any if None) of NN `eli`
    whose sentence or payload contains `match`; return the Lean name."""
    am = amending(eli)
    for a in am["articles"]:
        if art is not None and a["num"] != art:
            continue
        for k, it in enumerate(a["items"]):
            pay = [t for _, t in it["payload"]]
            if match in it["text"] or any(match in p for p in pay):
                name = ident("nn", eli, "c" + a["num"], str(k))
                if name not in defs:
                    defs[name] = (f"{doc(f'NN {eli} (amending act), članak {a['num']}., instruction {k + 1}, as published.')}\n"
                                  f"def {name} : Instruction where\n  nn := {slit(eli)}\n  art := {slit(a['num'])}\n"
                                  f"  text := {lit(it['text'])}\n  payload := {lst(pay)}\n")
                return name
    raise KeyError(f"{eli} čl. {art}: no instruction containing {match!r}")


def strings(name: str, comment: str, xs: list[str]) -> str:
    defs[name] = f"{doc(comment)}\ndef {name} : List Text := {lst(xs)}\n"
    return name


def claim(f: dict) -> list[str]:
    c = f["cert"]
    t = c["type"]
    if t == "unit_absent":
        a = article(c["act"], c["date"], c["art"])
        cite = f["evidence"]["citing"].split(" ovoga")[0]
        citer = article(c["act"], c["date"], "93")
        return [f"anyContains {citer}.paras {lit(cite)} = true",
                f"{a}.hasStavak {lit(c['stavak'])} = false",
                f"{a}.hasStavak {lit(c['control_stavak'])} = true"]
    if t == "article_deleted":
        citer = article(c["act"], c["date"], "66")
        dead = [article(c["act"], c["date"], n) for n in c["arts"]]
        alive = article(c["act"], c["date"], c["control_art"])
        return ([f"anyContains ({citer}.stavak (txt! \"1\")) {lit('članka 36. stavka 8., članka 40. stavka 9.')} = true"]
                + [f"{d}.deleted = true" for d in dead] + [f"{alive}.deleted = false"])
    if t == "text_absent":
        a = article(c["act"], c["date"], c["art"])
        ins = None
        for eli in f["sources"]:
            try:
                ins = instruction(eli, None, f["evidence"]["instruction"][:40])
                break
            except KeyError:
                continue
        assert ins, f["id"]
        return [f"contains {ins}.text {lit(c['needle'])} = true",
                f"anyContains ({a}.stavak {lit(c['stavak'])}) {lit(c['needle'])} = false",
                f"anyContains ({a}.stavak {lit(c['stavak'])}) {lit(c['control'])} = true"]
    if t == "level_mismatch":
        ins = instruction("2018/106/2065", "14", "Iza dosadašnjeg članka 17.")
        prev = instruction("2018/106/2065", "14", "stavci 3. do 16.")
        a66 = article("opz", "2017-01-01", "66")
        return [f"contains {ins}.text {lit('Iza dosadašnjeg članka 17., koji postaje stavak 18.')} = true",
                f"contains {prev}.text {lit('stavci 3. do 16. postaju stavci 4. do 17.')} = true",
                f"{a66}.hasStavak (txt! \"17\") = true",
                f"{a66}.hasStavak (txt! \"18\") = false"]
    if t == "no_label":
        ins = instruction(c["nn"], c["art"], c["match"])
        later = instruction("2022/114/1677", "9", "U stavku 3. riječi: »od 500,00")
        return [f"contains {ins}.text {lit(c['match'])} = true",
                f"({ins}.payload.head?.bind label).isNone = true",
                f"contains {later}.text (txt! \"stavku 3.\") = true"]
    if t == "verb_form":
        ins = instruction(c["nn"], c["art"], c["bad"])
        return [f"contains {ins}.text {lit(c['bad'])} = true",
                f"contains {ins}.text (txt! \"4. i 5«\") = true"]
    if t == "quotes_unbalanced":
        ins = instruction(c["nn"], c["art"], c["match"])
        return [f"countC '»' {ins}.text ≠ countC '«' {ins}.text"]
    if t == "quotes_unbalanced_payload":
        ins = instruction(c["nn"], c["art"], c["match"])
        return [f"countAll '»' ({ins}.text :: {ins}.payload) > countAll '«' ({ins}.text :: {ins}.payload)"]
    if t == "parens_unbalanced":
        a = article(c["act"], c["date"], c["art"])
        return [f"countAll '(' ({a}.stavak {lit(c['stavak'])}) ≠ countAll ')' ({a}.stavak {lit(c['stavak'])})"]
    if t == "bad_label":
        a = article(c["act"], c["date"], c["art"])
        return [f"{a}.paras.any (startsWith · {lit(c['prefix'])}) = true",
                f"{a}.hasStavak (txt! \"2\") = false",
                f"{a}.hasStavak (txt! \"1\") = true"]
    if t == "text_present_nn":
        ins = instruction(c["nn"], c["art"], c["needle"])
        return [f"(contains {ins}.text {lit(c['needle'])} || anyContains {ins}.payload {lit(c['needle'])}) = true"]
    if t == "regression":
        new = instruction(c["new"]["nn"], c["new"]["art"], c["new"]["needle"])
        old = instruction(c["old"]["nn"], c["old"]["art"], c["old"]["needle"])
        return [f"anyContains {new}.payload {lit(c['new']['needle'])} = true",
                f"anyContains {old}.payload {lit(c['old']['needle'])} = true",
                f"anyContains {old}.payload {lit(c['new']['needle'])} = false"]
    if t == "citation":
        ins = instruction("2020/138/2625", "17", "121/18.")
        srcs = json.loads((ROOT / "corpus" / "zpd" / "sources.json").read_text(encoding="utf-8"))
        issues = [f"{s['eli'].split('/')[1]}/{s['eli'][2:4]}." for s in srcs]
        lname = strings("zpd_issues", "NN issues (number/yy.) carrying Zakon o porezu na dohodak or an amendment of it, "
                        "from corpus/zpd/sources.json (ELI metadata plus the NN title index).", issues)
        eds = nn.editions(2018)
        defs["nn_2018_issues"] = (doc("Numbers of all regular issues of Narodne novine in 2018 (NN edition list).")
                                  + f"\ndef nn_2018_issues : List Nat := {eds!r}\n")
        return [f"contains {ins}.text (txt! \"106/18., 121/18. i 32/20.\") = true",
                f"{lname}.contains (txt! \"121/18.\") = false",
                f"{lname}.contains (txt! \"121/19.\") = true",
                "nn_2018_issues.contains 121 = false",
                f"nn_2018_issues.length = {len(eds)}"]
    if t == "list_stop":
        a = article(c["act"], c["date"], c["art"])
        prev = article(c["act"], c["prev_date"], c["art"])
        ins = instruction(c["nn"], c["nn_art"], c["match"])
        st = lit(c["stavak"])
        return [f"anyContains ({a}.stavak {st}) {lit(c['stop'])} = true",
                f"anyContains ({a}.stavak {st}) {lit(c['after'])} = true",
                f"contains {ins}.text {lit(c['match'])} = true",
                f"anyContains ({prev}.stavak {st}) {lit(c['stop'])} = true",
                f"anyContains ({prev}.stavak {st}) (txt! \"6. u iznosu\") = false"]
    if t == "flat_stavak":
        base = instruction("2016/115/2527", "9", "Članak 28. mijenja se i glasi")
        i20 = instruction("2020/138/2627", "4", "U članku 28. točki 1.")
        i22 = instruction("2022/114/1679", "7", "U članku 28. točki 1.")
        i23 = instruction("2023/114/1613", "8", "U članku 28. stavku 1.")
        return [f"{base}.payload.all (fun p => (label p).isNone) = true",
                f"anyContains {base}.payload (txt! \"1. 12% ako su\") = true",
                f"contains {i20}.text (txt! \"U članku 28. točki 1.\") = true",
                f"contains {i22}.text (txt! \"U članku 28. točki 1.\") = true",
                f"contains {i23}.text (txt! \"U članku 28. stavku 1. točki 1.\") = true"]
    if t == "double_stop":
        base = instruction("2016/115/2527", "9", "Članak 28. mijenja se i glasi")
        i19 = instruction("2019/121/2382", "10", "U članku 28.")
        i22 = instruction("2022/114/1679", "7", "U točki 2.")
        i23 = instruction("2023/114/1613", "8", "U točki 2.")
        return [f"anyContains {base}.payload (txt! \"jednaki ili veći od 3.000.000,01 kuna.«.\") = true",
                f"contains {i19}.text (txt! \"»3.000.000,01 kuna« zamjenjuju se riječima: »7.500.000,01 kuna«\") = true",
                f"contains {i22}.text (txt! \"»jednaki ili veći od 7.500.000,01 kuna« zamjenjuju\") = true",
                f"contains {i22}.text (txt! \"riječima: »veći od 995.421,06 eura.«\") = true",
                f"contains {i23}.text (txt! \"»995.421,06 eura« zamjenjuju se riječima: »1.000.000,00 eura«\") = true"]
    if t == "meta_link":
        md = nn.metadata(c["nn"])
        first = next(it["text"] for a in amending(c["nn"])["articles"] for it in a["items"])
        fname = ident("nn", c["nn"], "first")
        defs[fname] = f"{doc("First instruction of NN " + c["nn"] + ", as published.")}\ndef {fname} : Text := {lit(first)}\n"
        am = strings(ident("nn", c["nn"], "amends"), f"ELI metadata of NN {c['nn']}: eli:amends.", md["rel"].get("amends", []))
        out = [f"contains {fname} {lit(c['names'])} = true",
               f"contains {fname} {lit(c['not_names'])} = false",
               f"{am} = [{lit(c['linked_to'])}]"]
        if c["actual"].count("/") == 2:
            ab = strings(ident("eli", c["actual"], "amended_by"), f"ELI metadata of NN {c['actual']}: eli:amended_by.",
                         nn.metadata(c["actual"])["rel"].get("amended_by", []))
            out.append(f"{ab}.contains {lit(c['nn'])} = false")
        return out
    raise ValueError(t)


def main() -> None:
    thms = []
    for f in FINDINGS:
        parts = claim(f)
        name = f["id"].replace("-", "_")
        body = " ∧\n    ".join(parts)
        d = (f"**{f['id']}** — {f['kind']} ({f['act']}; {'live' if f['live'] else 'historical'}; "
             f"{f['period']}).\n\n{f['where']}.\n\n{f['summary']}\n\nSources: NN " + ", ".join(f["sources"]) + ".")
        thms.append(f"{doc(d)}\ntheorem {name} :\n    {body} := by\n  decide +kernel\n")
    head = ("/-!\n# Fault certificates for Croatian tax legislation\n\n"
            "Generated by `audit/gen_lean_faults.py` from `audit/findings.json`; do not edit.\n"
            "Each theorem is closed by `decide +kernel`: the kernel evaluates the claim on the\n"
            "embedded text, which is copied verbatim from the consolidated corpus or the NN act.\n-/\n"
            "import HrTax.Text\n\nset_option maxRecDepth 100000\n\nnamespace HrTax.Faults\nopen HrTax\n\n")
    # module docstring must follow imports in Lean 4
    head = head.replace("import HrTax.Text\n\n", "")
    head = "import HrTax.Text\n\n" + head
    OUT.write_text(head + "\n".join(defs.values()) + "\n" + "\n".join(thms) + "\nend HrTax.Faults\n", encoding="utf-8")
    print(f"{len(thms)} certificates, {len(defs)} data definitions -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
