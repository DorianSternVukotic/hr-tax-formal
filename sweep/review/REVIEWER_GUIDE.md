# Reviewer guide: drafting-fault candidates in Croatian laws

You review candidates produced by automatic detectors that ran over every
Croatian law in force (texts from Narodne novine, NN).  For each candidate
decide whether it is a **real drafting fault in the published text** or an
**artefact of our pipeline** (parsing / consolidation / detector logic).

Working directory: `C:\Devstuff\politics\hr-tax-formal`.  Run Python as
`python -I -X utf8 …` (Git Bash).  **No network access**: use only the tools
below, which read the local cache.  Do not edit any file except your own
verdict file(s).

## Inputs

`sweep/review/batch_NNN.json` — a list of packets.  Common fields: `cid`,
`kind`, `review_category`, `law` (title), `slug`, `notes`.

* **REF** (cross-reference to a unit that does not exist):
  `reference` (the cited words), `problem`, `status` (dangling = unit absent;
  deleted = unit exists as "Brisan."; misplaced = level word wrong),
  `citing_paragraph`, `published_in` (ELI of the NN act whose text contains the
  reference verbatim), `target_law`, `target_article_then` (the target article
  in our consolidated version on the last date checked), `dates`
  [first, last date the problem holds], `unit_last_existed` (last version date
  in which the cited unit existed; null = never in our data),
  `target_article_change_log` (every amending instruction we applied to that
  article, with status), `target_law_sources` (ELIs of the base act and its
  amendments), `citing_text_in_force_today`.
* **F3** (amending instruction that cannot be applied): `instruction`,
  `why`, `locator`, `article_before` (the article as we had it just before),
  `article_change_log`, `law_sources`, `target_in_published_acts`.
* **CIT** (gazette citation "(»Narodne novine«, br. …)"): `type`, `cited`,
  `context`, `issues`, `issue_titles` (titles of all acts in that NN issue),
  `cited_law_publications` (ELIs of the cited law's acts).
* **F4 / F5 / META / STALE**: `evidence` / `context` fields.

## Tools (cache only)

```
python -I -X utf8 sweep/show.py <eli> --grep "text" [--context 2]   # blocks of an act containing text
python -I -X utf8 sweep/show.py <eli> --art 19                       # one article of an act as published
python -I -X utf8 sweep/show.py <eli>                                # whole act, numbered blocks
python -I -X utf8 sweep/show.py --law <slug> --date 2026-12-03 --art 19   # our consolidated article on a date
grep '"eli": "2013/' data/nn_index.jsonl | grep '"2013/168/' # titles in an issue (index: one JSON per act)
```
ELI = year/issue/act-number, e.g. `2016/115/2525` = NN 115/2016, act 2525.
Base laws and amendments are in `target_law_sources` / `law_sources`.

## How to judge

Judge against the **published NN text**, not our consolidation; use our
consolidation only as a guide.  Typical artefacts:
* the parser missed a unit: stavci not labelled "(1)", "(2)" but written as
  plain paragraphs; points labelled "a)" instead of "1."; podstavci with "–";
  an article whose number is printed oddly;
* the reference is to **another law** (e.g. "članka 5. Zakona o X" where the
  detector took it as "ovoga Zakona", or an older law with the same name,
  identifiable by the NN citation that follows);
* the unit was inserted by an amendment that our consolidator failed to apply
  (look at `target_article_change_log` / the amending acts);
* the amending instruction is fine but our consolidator located it wrongly.

It **is a fault** when, reading the published texts, a careful lawyer would
find that the cited unit does not exist (or was deleted / renumbered by an
amendment without the reference being updated), that an instruction cannot
be carried out as worded (quoted words not in the stated unit, unit missing),
that a gazette citation is impossible or wrong, that labels are duplicated or
skipped, or that quotation marks / parentheses are unbalanced in the printed
text.  A reference that is merely imprecise but unambiguous is still a fault
if the cited unit does not exist; mark such cases `"severity": "clerical"`.

Decisions for recurring cases (apply consistently):
* **Near-miss quotes** in an amending instruction (another word form,
  "ili" for "i", a word left out or added): the instruction cannot be applied
  as worded → `fault`, `unappliable-text-not-in-unit`, `clerical`.
* **Unit exists at another level** (cited "točka" is a podtočka, "stavak"
  is a točka, "podstavak 10." where točke 1–10 exist): `fault`,
  `wrong-unit-level`, `clerical`.
* **Dash items cited by position** as "podtočka N" / "podstavak N" / "alineja
  N" where the N-th dash item exists: **not** a fault (common practice) →
  `artefact`, cause "detector: positional dash item".
* **A single-stavak article cited as "stavak N"** with N > 1 where the
  article has N sentences: `fault`, `reference-to-nonexistent-unit`,
  `clerical` (say which sentence was probably meant) — **but only for acts
  published from 2000 on.**  The NN web text of older acts is a later
  transcription (hard-wrapped lines, OCR slips such as "č" for "ć") that often
  merges the printed paragraphs into one; there the case is `unclear`, cause
  "digitisation: paragraph breaks possibly lost".  The same holds for any
  pre-2000 fault that rests only on paragraph or line structure (unlabelled
  stavci, alineje); faults resting on words, numbers or labels stand.
* **Same amending act renumbered first**: if an earlier instruction of the
  same act deleted/inserted/renumbered units and the failing instruction
  is worded consistently with that (old or new numbering as the act says),
  it is our `artefact`.  If the act is internally inconsistent (uses the
  new number where it says "dosadašnji", or vice versa), it is a `fault`.
* **Earlier failure in our pipeline**: if an earlier amendment was not
  applied by us and the published texts show the targeted words/unit did
  exist when the instruction took effect → `artefact` ("consolidation:
  earlier amendment not applied").
* Print the batch completely (in parts if needed); never judge a packet you
  did not see.

For **CIT issue-without-act** (category "B+ CIT …"): the law cites "Zakon o X
(»Narodne novine«, br. …, N/YY …)" but no act in issue N/YY (see
`issue_titles`) is an act of Zakon o X, and a text search of that issue found
no act naming it.  Check `cited_law_publications` (the law's real issues):
* a digit slip or wrong issue (e.g. 11/03 for 111/03; an issue of another law
  copied over) → `fault`, `wrong-gazette-issue`, `clerical`; say what was meant;
* the issue holds a Constitutional Court decision, a correction (ispravak) or
  an authentic interpretation concerning the law, or an act that amends the law
  under a different title → `artefact` ("catalogue: act not in law family");
* the name refers to another law (older law of the same name, a different
  "Zakon o X i Y") → `artefact` ("scope: another law").
Use `grep '"eli": "YYYY/N/' data/nn_index.jsonl` and `show.py <eli> --grep` to
read the acts in the issue.

For **F5 quote-closed-mid-insertion**: an instruction inserts several articles
("članci 126.a i 126.b koji glase:") but the published text closes the »…«
quotation (« or «.) at the end of an earlier inserted article, prints the next
one outside the quotation, and closes again at the end.  Confirm with
`show.py <eli> --art <article of the amending act>`; if so → `fault`,
`unbalanced-quote`, `clerical`, citing_quote = the block that closes early.

For REF with `unit_last_existed` set, check which amendment removed or
renumbered the unit and whether that amendment (or a later one) updated the
citing text; if not, it is a fault of type `dangling-after-amendment`.

## Output

Write **one JSON file per batch**: `sweep/review/verdicts/batch_NNN.json`,
a list with one object per packet, same order:

```json
{"cid": "C01234",
 "verdict": "fault" | "artefact" | "unclear",
 "fault_type": "dangling-after-amendment | reference-to-nonexistent-unit | reference-to-deleted-unit | wrong-unit-level | wrong-article-number | unappliable-text-not-in-unit | unappliable-unit-missing | unappliable-wrong-locator | nonexistent-gazette-issue | wrong-gazette-issue | omitted-gazette-issue | misnamed-law | duplicate-label | skipped-label | unbalanced-quote | unbalanced-paren | stale-reference | metadata | other",
 "artefact_cause": "short phrase, only for artefacts (e.g. 'parser: unlabelled stavci', 'scope: another law', 'consolidation: insert not applied')",
 "severity": "substantive | clerical",
 "explanation": "1–3 sentences in English: what is wrong, and what was probably meant",
 "evidence": {"citing_eli": "…", "citing_quote": "verbatim words from that act",
              "target_eli": "…", "target_quote": "verbatim words showing the actual numbering/content"}}
```
* `citing_quote` / `target_quote` must be **exact substrings** of the act text as
  `show.py` prints it (one block, no ellipsis, 5–40 words), so a machine can
  check them.  For F3 put the amending act in `citing_eli` and the instruction
  words in `citing_quote`; put the act that last set the target text in
  `target_eli` with the text actually there in `target_quote`.
* Omit `evidence` fields you cannot fill; omit `fault_type`/`severity` for
  artefacts.  Be decisive; use "unclear" only when the published texts
  genuinely do not settle it.
* Work efficiently: many packets can be judged from the packet alone; use
  `show.py` when the packet leaves doubt, and always to obtain verbatim quotes
  for faults.
