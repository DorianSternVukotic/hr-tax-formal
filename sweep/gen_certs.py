"""Generate ranija-istrazivanja/lean/HrTax/Sweep/*.lean: one decide-checked certificate per
verified finding of the all-laws sweep (sweep/findings.json).

Same method as audit/gen_lean_faults.py: every certificate is a conjunction
of Bool claims that the Lean kernel evaluates on text copied verbatim from the
consolidated sweep corpus or from the amending act as published in Narodne
novine, with its provenance in the docstring.  Certificate types are generic
(no act-specific code), so any finding of a kind below can be certified:

  ref_article_absent   the citing text names članak N; the target act (in the
                       version in force that day) has no article N
  ref_article_deleted  … article N exists only as "Brisan."
  ref_stavak_absent    … article A has no stavak N (and has stavak `control`)
  ref_point_absent     … stavak S of article A has no točka N
  unappliable          an amending instruction quotes `needle` for article A;
                       the article in force when it took effect lacks it
  cit_nonexistent      a citation names issue N/YY.; NN had no such issue
  cit_wrong_issue      a citation of law L names issue N/YY.; no act in that
                       issue has L's name in its title
  quotes_unbalanced    an instruction as published opens more »…« than it closes
  parens_unbalanced    a stavak in force has unbalanced parentheses
  dup_label            an article in force repeats a stavak label
  dup_article          a law in force has two articles with the same number
  meta_link            ELI metadata links an amendment to the wrong act
  unappliable_unit     an amending instruction names stavak/točka/članak N of
                       article A; the article in force when it took effect has none
  name_mismatch        a text names law L with a slip: the text contains the slipped
                       name, L's printed title (verbatim heading) contains the right
                       name and not the slipped one
  wrong_level          an amending instruction calls unit N a "podstavak"; the
                       article in force has a numbered točka N
  quote_closed_mid     an amending article that inserts several articles closes
                       more »…« quotations than it opens (one closed early)
  title_slip           the NN register title of an act (ELI metadata or search index)
                       contains a misspelt word that its printed heading does not

Usage: python -I -X utf8 sweep/gen_certs.py   (after sweep/findings.json exists)
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ingest"))
sys.path.insert(0, str(ROOT / "audit"))
sys.path.insert(0, str(ROOT / "sweep"))
import nn  # noqa: E402
import gen_lean_faults as G  # noqa: E402  (helpers: lit, slit, doc, ident, lst, instruction, strings)
from build_all import plan  # noqa: E402

FINDINGS = ROOT / "sweep" / "findings.json"
OUTDIR = ROOT / "ranija-istrazivanja" / "lean" / "HrTax" / "Sweep"
LAWS = {l["slug"]: l for l in json.loads((ROOT / "sweep" / "laws.json").read_text(encoding="utf-8"))["laws"]}
INDEX: dict = {}
PER_FILE = 25

lit, slit, doc, ident, lst = G.lit, G.slit, G.doc, G.ident, G.lst


def version(act: str, date: str) -> dict:
    return json.loads((ROOT / "sweep" / "corpus" / act / "versions" / f"{date}.json").read_text(encoding="utf-8"))


def in_force(act: str, date: str) -> str:
    """Date of the version of `act` in force on `date`."""
    ds = sorted(p.stem for p in (ROOT / "sweep" / "corpus" / act / "versions").glob("*.json"))
    cands = [d for d in ds if d <= date]
    return cands[-1] if cands else ds[0]


def name(act: str) -> str:
    return LAWS[act]["title"]


def article(act: str, date: str, num: str) -> str:
    nm = ident("s", act, date, "c" + num)
    if nm not in G.defs:
        a = next(x for x in version(act, date)["articles"] if x["num"] == num)
        base, _ = plan(LAWS[act])
        G.defs[nm] = (f"{doc(f'{name(act)}, članak {num}., as in force from {date} (consolidated from NN {base} and its amendments).')}\n"
                      f"def {nm} : Article where\n  num := {slit(num)}\n  paras := {lst(a['paras'])}\n")
    return nm


def article_nums(act: str, date: str) -> str:
    nm = ident("s", act, date, "nums")
    if nm not in G.defs:
        nums = [a["num"] for a in version(act, date)["articles"]]
        G.defs[nm] = (f"{doc(f'Numbers of all articles of {name(act)} in force from {date}.')}\n"
                      f"def {nm} : List Text := {lst(nums)}\n")
    return nm


def load_index() -> None:
    if INDEX:
        return
    for line in (ROOT / "data" / "nn_index.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        y, i, _ = r["eli"].split("/")
        INDEX.setdefault((int(i), int(y)), []).append(re.sub(r"\s+", " ", r["title"]).strip())


_ISSUE_SRC: dict = {}


def issues_of(year: int) -> tuple[str, str]:
    """Lean name of the list of issue numbers of `year`, and its source."""
    nm = f"nn_{year}_issues"
    src = _ISSUE_SRC.get(nm, "")
    if nm not in G.defs:
        src = "NN edition list (narodne-novine.nn.hr)"
        try:
            eds = sorted(int(x) for x in nn.editions(year)) if year >= 2015 else []
        except Exception:
            eds = []
        if not eds:
            load_index()
            eds = sorted({i for (i, y) in INDEX if y == year})
            src = "NN search listing, one request per issue number 1–180 (data/nn_index.jsonl)"
        G.defs[nm] = (f"{doc(f'Numbers of all issues of Narodne novine (official part) in {year}; source: {src}.')}\n"
                      f"def {nm} : List Nat := {eds!r}\n")
        _ISSUE_SRC[nm] = src
    return nm, src


def text_of(where: dict) -> str:
    """A Lean `Text` term for the paragraph or instruction a claim is about."""
    if where.get("nn"):
        ins = G.instruction(where["nn"], where.get("art"), where["match"])
        return f"({ins}.text :: {ins}.payload)"
    a = article(where["act"], where["date"], where["art"])
    return f"{a}.paras"


def claim(f: dict) -> list[str]:
    c = f["cert"]
    t = c["type"]
    if t.startswith("ref_"):
        citing = text_of(c["citing"])
        out = [f"anyContains {citing} {lit(c['citing']['needle'])} = true"]
        ta, td = c["target_act"], c["target_date"]
        if t == "ref_article_absent":
            nums = article_nums(ta, td)
            out += [f"{nums}.contains {lit(c['num'])} = false"]
            if c.get("control"):
                out += [f"{nums}.contains {lit(c['control'])} = true"]
        elif t == "ref_article_deleted":
            out += [f"{article(ta, td, c['num'])}.deleted = true"]
        elif t == "ref_stavak_absent":
            a = article(ta, td, c["art"])
            out += [f"{a}.hasStavak {lit(c['num'])} = false"]
            if c.get("control"):
                out += [f"{a}.hasStavak {lit(c['control'])} = true"]
            if c.get("max_paras") is not None:  # not even an unlabelled N-th paragraph
                out += [f"{a}.paras.length < {int(c['num'])}"]
            if c.get("point_instead"):  # the article has a točka with that number
                out += [f"hasPoint {a}.paras {lit(c['point_instead'])} = true"]
        elif t == "ref_point_absent":
            a = article(ta, td, c["art"])
            ps = f"({a}.stavak {lit(c['stavak'])})" if c.get("stavak") else f"{a}.paras"
            out += [f"hasPoint {ps} {lit(c['num'])} = false"]
            if c.get("control"):
                out += [f"hasPoint {ps} {lit(c['control'])} = true"]
            if c.get("found_in"):  # the točka is in another stavak of the article
                out += [f"hasPoint ({a}.stavak {lit(c['found_in'])}) {lit(c['num'])} = true"]
        else:
            raise ValueError(t)
        return out
    if t == "unappliable":
        ins = G.instruction(c["nn"], c.get("nn_art"), c["match"])
        a = article(c["act"], c["date"], c["art"])
        ps = f"({a}.stavak {lit(c['stavak'])})" if c.get("stavak") else f"{a}.paras"
        out = [f"(contains {ins}.text {lit(c['needle'])} || anyContains {ins}.payload {lit(c['needle'])}) = true",
               f"anyContains {ps} {lit(c['needle'])} = false"]
        if c.get("control"):
            out.append(f"anyContains {ps} {lit(c['control'])} = true")
        return out
    if t == "cit_nonexistent":
        txt = text_of(c["where"])
        nm, _ = issues_of(c["year"])
        return [f"anyContains {txt} {lit(c['needle'])} = true",
                f"{nm}.contains {c['issue']} = false",
                f"{nm}.length = {len(_list(nm))}"]
    if t == "cit_wrong_issue":
        load_index()
        txt = text_of(c["where"])
        titles = INDEX.get((c["issue"], c["year"]), [])
        tn = G.strings(ident("nn", str(c["year"]), str(c["issue"]), "titles"),
                       f"Titles of all acts in NN {c['issue']}/{c['year']} (official part), from the NN search listing.",
                       titles)
        out = [f"anyContains {txt} {lit(c['needle'])} = true",
               f"{tn}.length = {len(titles)}",
               f"noneContains {tn} {lit(c['law_name'])} = true"]
        for alt in c.get("law_name_variants", []):
            out.append(f"noneContains {tn} {lit(alt)} = true")
        return out
    if t == "quotes_unbalanced":
        ins = G.instruction(c["nn"], c.get("nn_art"), c["match"])
        return [f"countAll '»' ({ins}.text :: {ins}.payload) ≠ countAll '«' ({ins}.text :: {ins}.payload)"]
    if t == "parens_unbalanced":
        a = article(c["act"], c["date"], c["art"])
        ps = f"({a}.stavak {lit(c['stavak'])})" if c.get("stavak") else f"{a}.paras"
        return [f"countAll '(' {ps} ≠ countAll ')' {ps}"]
    if t == "dup_label":
        a = article(c["act"], c["date"], c["art"])
        return [f"hasDup {a}.stavci = true"]
    if t == "dup_article":
        return [f"hasDup {article_nums(c['act'], c['date'])} = true"]
    if t == "meta_link":
        return G.claim({"cert": c, **f})
    if t == "unappliable_unit":
        ins = G.instruction(c["nn"], c.get("nn_art"), c["match"])
        out = [f"contains {ins}.text {lit(c['match'])} = true"]
        if c["unit"] == "članak":
            out.append(f"{article_nums(c['act'], c['date'])}.contains {lit(c['num'])} = false")
            return out
        a = article(c["act"], c["date"], c["art"])
        if c["unit"] == "stavak":
            out += [f"{a}.hasStavak {lit(c['num'])} = false", f"{a}.paras.length < {int(c['num'])}"]
        else:
            out.append(f"hasPoint {a}.paras {lit(c['num'])} = false")
        return out
    if t == "name_mismatch":
        txt = text_of(c["where"])
        tn = G.strings(ident("nn", c["title_eli"], "heading"),
                       f"Heading blocks of NN {c['title_eli']} as printed (the act's own title).", c["title_blocks"])
        return [f"anyContains {txt} {lit(c['needle'])} = true",
                f"anyContains {tn} {lit(c['correct'])} = true",
                f"noneContains {tn} {lit(c['needle'])} = true"]
    if t == "meta_wrong_link":
        ins = G.ident("nn", c["nn"], "first")
        G.defs[ins] = f"{doc('First instruction of NN ' + c['nn'] + ', as published.')}\ndef {ins} : Text := {lit(c['first'])}\n"
        am = G.strings(ident("nn", c["nn"], "amends"), f"ELI metadata of NN {c['nn']}: eli:amends.", c["amends"])
        return [f"contains {ins} {lit(c['names'])} = true",
                f"contains {ins} {lit(c['not_names'])} = false",
                f"{am}.contains {lit(c['linked_to'])} = true"]
    if t == "meta_missing_link":
        tn = G.strings(ident("nn", c["nn"], "title"), f"Title of NN {c['nn']} in the NN register.", [c["title"]])
        ab = G.strings(ident("eli", c["base"], "amended_by"), f"ELI metadata of NN {c['base']}: eli:amended_by.", c["amended_by"])
        return [f"anyContains {tn} {lit(c['names'])} = true",
                f"{ab}.contains {lit(c['nn'])} = false"]
    if t == "wrong_level":
        ins = G.instruction(c["nn"], c.get("nn_art"), c["match"])
        a = article(c["act"], c["date"], c["art"])
        return [f"contains {ins}.text {lit(c['word'])} = true",
                f"hasPoint {a}.paras {lit(c['num'])} = true"]
    if t == "quote_closed_mid":
        tn = G.strings(ident("nn", c["nn"], "c" + c["art"], "printed"),
                       f"NN {c['nn']} (amending act), članak {c['art']}., all blocks as printed.", c["blocks"])
        return [f"anyContains {tn} {lit(c['announce'])} = true",
                f"countAll '»' {tn} < countAll '«' {tn}"]
    if t == "title_slip":
        rn = G.strings(ident("nn", c["eli"], "register_title"),
                       f"Title of NN {c['eli']} in the NN register ({c['register']}).", [c["register_title"]])
        tn = G.strings(ident("nn", c["eli"], "heading"),
                       f"Heading blocks of NN {c['eli']} as printed.", c["title_blocks"])
        out = [f"anyContains {rn} {lit(c['wrong'])} = true",
               f"noneContains {tn} {lit(c['wrong'])} = true",
               f"anyContains {tn} {lit(c['right'])} = true"]
        if c.get("wrong_upper"):
            out.append(f"noneContains {tn} {lit(c['wrong_upper'])} = true")
        return out
    raise ValueError(t)


def _list(nm: str) -> list:
    return eval(G.defs[nm].split(":= ", 1)[1])  # the issue list we just wrote


def main() -> None:
    findings = [f for f in json.loads(FINDINGS.read_text(encoding="utf-8")) if f.get("cert")]
    OUTDIR.mkdir(parents=True, exist_ok=True)
    for old in OUTDIR.glob("*.lean"):
        old.unlink()
    chunks = [findings[i:i + PER_FILE] for i in range(0, len(findings), PER_FILE)]
    mods = []
    for k, chunk in enumerate(chunks):
        G.defs.clear()
        thms = []
        for f in chunk:
            parts = claim(f)
            nm = f["id"].replace("-", "_")
            body = " ∧\n    ".join(parts)
            d = (f"**{f['id']}** — {f['kind']} ({name(f['act']) if f['act'] in LAWS else (f.get('law') or f['act'])}; "
                 f"{'live' if f['live'] else 'in an amending act' if f['live'] is None else 'historical'}; {f['period']}).\n\n{f['where']}.\n\n{f['summary']}\n\n"
                 "Sources: NN " + ", ".join(f["sources"]) + ".")
            thms.append(f"{doc(d)}\ntheorem {nm} :\n    {body} := by\n  decide +kernel\n")
        mod = f"Part{k + 1:02d}"
        head = ("import HrTax.Text\n\n/-!\n# Drafting-fault certificates, all-laws sweep, part "
                f"{k + 1}\n\nGenerated by `sweep/gen_certs.py` from `sweep/findings.json`; do not edit.\n-/\n\n"
                f"set_option maxRecDepth 100000\n\nnamespace HrTax.Sweep.{mod}\nopen HrTax\n\n")
        # data constants are only ever reduced by the kernel (decide +kernel), so they need no
        # compiled code; as plain defs they made Lean emit 40-170 MB of C per module
        data = re.sub(r"(?m)^def ", "noncomputable def ", "\n".join(G.defs.values()))
        (OUTDIR / f"{mod}.lean").write_text(head + data + "\n" + "\n".join(thms)
                                            + f"\nend HrTax.Sweep.{mod}\n", encoding="utf-8")
        mods.append(mod)
    (ROOT / "ranija-istrazivanja" / "lean" / "HrTax" / "Sweep.lean").write_text(
        "".join(f"import HrTax.Sweep.{m}\n" for m in mods), encoding="utf-8")
    print(f"{len(findings)} certificates in {len(mods)} modules -> ranija-istrazivanja/lean/HrTax/Sweep/")


if __name__ == "__main__":
    main()
