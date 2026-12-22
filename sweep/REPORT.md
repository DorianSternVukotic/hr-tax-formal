# All Croatian laws in force: a drafting-fault sweep

*Pregled hrvatskog zakonodavstva, sweep report of 3 December 2026. Research document, not legal advice.*

## 1. Summary

The tax study ([in the git history](https://github.com/DorianSternVukotic/pregled-hrvatskog-zakonodavstva/blob/1ac15d4c7194def875041276b3a52a72e8e7cc45/ranija-istrazivanja/findings/REPORT.md)) is here extended from six tax instruments to **every Croatian law in force**. Each law's history was rebuilt from Narodne novine (NN). Mechanical detectors flagged places where the text cannot be right. A reviewer read every flagged place that could be a real fault against the published NN text. Each verified fault that can be stated as a claim about the text received a Lean 4 certificate checked by the kernel.

1. **Corpus.** The catalogue lists 1,762 laws published in NN from 1990 to 2026; 989 of them were in force at the time of the sweep. The history of each was rebuilt from the official ELI data: 1,012 builds, with no build errors, including 23 laws that a first repeal scan then set aside. The consolidator handled 39,662 amending instructions:
   - 28,193 applied;
   - 7,589 provisions of the amending act itself;
   - 1,075 failed;
   - 2,535 not parsed;
   - 270 widened, ignored or repaired.

   A second repeal scan after the review found 15 more laws repealed, which leaves **974 laws in force** (§7.1).
2. **Candidates.** Seven detector families produced **10,369 candidates**:
   - cross-references to units that do not exist (REF);
   - amendments that cannot be applied as worded (F3);
   - duplicate or skipped labels (F4);
   - unbalanced quotes or parentheses (F5);
   - wrong gazette citations (CIT);
   - ELI metadata (META);
   - citations of repealed laws (STALE).

   A separate check found misspelt register titles (TITLE).

   Automatic checks sorted them into tier A (738), B (3,662) and C (5,969).
3. **Review.** **1,274 candidates** were read against the published NN text by reviewer agents with a fixed guide (`sweep/review/REVIEWER_GUIDE.md`). Coverage was every tier-A candidate, the 85 "B+" citation candidates, every small category, and random samples of 15 (tier B) or 8 (tier C) from the rest. Results:
   - **413 faults, 806 artefacts and 55 unclear.**
   - Every quotation a reviewer gave as evidence was checked by machine to occur verbatim in the cited act; there were 0 mismatches.
   - The main session overrode 27 verdicts, corrected two descriptions and corrected ten dates (§2.5). Seventeen of the overrides came from checks after the review: against Constitutional Court decisions, published corrections and partial repeals made by other laws, none of which the consolidator applies (§7.2); against zakon.hr, a consolidation kept independently of ours (§8); and, for six, a re-reading of the top findings against the enacted text, which showed a penal article that had lapsed when the euro came in and four amendments our consolidation had misapplied or misread.
   - A rule for the pre-2000 web text turned 36 structure-only faults into "unclear".
4. **Verified findings.** There are **410 verified findings in 202 laws**:
   - 398 from the review, after merging 15 duplicates;
   - 12 misspelt register titles from a separate check.

   **261 are live**: the faulty text, link or title is part of the law as in force today (the text in force on 3 December 2026), in 148 laws. Most are clerical (401). **9 are substantive**: the text as written does not work, or points to the wrong rule.
5. **Certificates.** **336 findings carry a Lean certificate** (`Part01–14.lean`, no longer in the current version: [last version in the git history](https://github.com/DorianSternVukotic/pregled-hrvatskog-zakonodavstva/tree/1ac15d4c7194def875041276b3a52a72e8e7cc45/ranija-istrazivanja/lean/HrTax/Sweep)). All 336 theorems are proved by `decide +kernel` over text copied verbatim from NN. They depend on no axiom except `propext`, and there is no `sorry` or `native_decide`.
6. **Estimate for the whole candidate pool.** The categories were reviewed fully or by sample. Projecting from them gives about **1,150 drafting faults** of these kinds in the laws in force, with a 95 % lower bound of about **700** (§3).
7. **Independent cross-check.** zakon.hr, a free private consolidation, carries 222 of the 236 live findings it can be compared on. It prints the same faulty words in 216 of them and agrees about the target in 156 of 166. Where it differs, it showed four of our findings to be wrong (withdrawn); it is itself stale in two cases; and in four it silently repaired the NN text, once by dropping three stavci no act deleted. Regulators' own texts (HANFA, Hrvatska revizorska komora, Porezna uprava) and the official pročišćeni tekstovi in NN repeat the faults they contain. The Sabor's drafting rules contain no duty to update references after an amendment, and no Croatian study has counted such faults before (§8).

What the findings are:

| Fault | Findings | Live | Certified |
|---|---:|---:|---:|
| Cross-reference to an article, stavak or točka that was deleted or renumbered by a later amendment that did not update the reference | 116 | 113 | 110 |
| Cross-reference to a unit that never existed (wrong number, wrong article, copied from elsewhere) | 52 | 47 | 48 |
| Unit cited at the wrong level ("stavak" for a točka, "podstavak" for a točka) | 22 | 14 | 12 |
| Amending instruction whose quoted words are not in the unit ("near-miss" quotes), or whose unit does not exist | 80 | 0 | 71 |
| Gazette citation of an issue that does not exist or carries no act of the law; misnamed law; omitted issue | 52 | 32 | 47 |
| Quotation marks or parentheses unbalanced in the printed text | 38 | 14 | 6 |
| Duplicate or missing labels (two articles 41, two stavci 13) | 15 | 8 | 12 |
| ELI metadata linking an act to the wrong law, or missing a real amendment | 13 | 13 | 13 |
| NN register title misspelt (the act cannot be found by its correct title) | 12 | 12 | 12 |
| Other (citation list mixing two different laws, garbled point) | 10 | 8 | 5 |
| **All** | **410** | **261** | **336** |

### Highlights

- **Penal provisions pointing to deleted obligations.** About 18 live faults sit in misdemeanour provisions of about 13 laws. A fine "for acting contrary to članak X" is hard to impose once članak X is gone. Examples:
  - *Zakon o gospodarenju otpadom*, čl. 166 st. 1, the catch-all fine for breaching the implementing regulations, cites them as "iz članka 184. stavak 1. i 2."; they are in čl. 185. Courts have split on it (§ court pilot, `courts/PILOT.md`).
  - *Zakon o zaštiti pučanstva od zaraznih bolesti*, čl. 76, cites "članka 58. – 62.". Članak 62 was deleted by NN 130/17.
  - *Zakon o lovstvu*, čl. 98, cites "stavka 11. ovoga članka". The intended reference is čl. 75 st. 11, copied without the article number.
- **References that now point to a different rule.** *Zakon o reviziji* čl. 19 st. 2 cites "stavka 1. točaka 4. i 6.". NN 151/25 deleted točka 1 and renumbered the rest. Točka 6 no longer exists, and točka 4 now names a different ground; 3 and 5 are meant. This has been in force since 31 December 2025.
- **Old deletions never followed through.** *Zakon o tržištu kapitala* čl. 356, 364 and 371 cite čl. 355, deleted by NN 83/21. The law has been amended three times since without fixing them.
- **References to units that never existed.**
  - *Zakon o vodama* čl. 211 cites "članka 210. stavka 8.". Članak 210 has seven stavaka.
  - *Zakon o gospodarenju otpadom* čl. 166 (penal) cites implementing rules in "članka 184. stavak 1. i 2.". Članak 184 is a one-sentence transitional provision.
  - *Zakon o državnim maticama* čl. 35 contains a paragraph copied from the penal article 46.
- **One typo, in five laws.** "11/03" for NN 111/03, an amendment of the old Kazneni zakon, appears in five laws: Zakon o civilnim stradalnicima, Zakon o hrvatskim braniteljima, Zakon o nezastarijevanju, Zakon o obrtu and Zakon o pravnim posljedicama osude.
- **Other wrong issues.**
  - Issues that never existed are cited: NN **121/2018**, **168/2013** and **250/2014**. In 2018 the last issue was 120, in 2013 it was 160 and in 2014 it was 157.
  - *Obiteljski zakon* cites the Zakon o parničnom postupku with NN 26/91 four times; that issue holds no act of it.
  - The Zakon o provedbi Uredbe (EU) 2019/2088 cites the Zakon o mirovinskim osiguravajućim društvima as NN 27/14 four times; it is 22/14.
- **Two stavci with the same number.** *Zakon o tržištu toplinske energije* čl. 53 had two stavci (13) from 2015 to 2025.
- **Metadata.** NN's ELI metadata does two kinds of wrong linking:
  - It lists Uredbe on excise rates as amending the Zakon o trošarinama, and a Pravilnik o žigu amendment as amending the Zakon o žigu.
  - It omits genuine amendments, among them one of the Zakon o porezu na dohodak (NN 32/20), from the base law's `amended_by`.

  Twelve NN register titles are misspelt ("Zakonn", "samooupravi", "o oboljšanju"), so a search for the correct title misses the act.

The sweep also gives negative results: some kinds of detector hits turned out to be almost never real (§3.3).

## 2. Method

### 2.1 Catalogue and consolidation (`sweep/catalog.py`, `sweep/build_all.py`, `ingest/`)

- **Index.** An index of 98,366 NN acts from 1990 to 2026 (titles and ELI ids) was built from NN's own listings. It was fetched at no more than 3 requests per second and cached under `data/`.
- **Catalogue.** Every "Zakon …" in the index was grouped into a law family:
  - a base act;
  - its amendments ("o izmjenama i dopunama …");
  - pročišćeni tekstovi;
  - corrections.

  Families are matched by normalised title.
- **Repeals.** A repeal scan (`sweep/repeals.py`) read every law's text for clauses of the form "prestaje važiti Zakon o X (»Narodne novine«, br. …)". It also used the ELI repeal metadata. Laws replaced by a newer law of the same name were also taken out.
- **Consolidation.** Each law in force was consolidated mechanically. It uses the parser and consolidator of the tax study, extended for the sweep. One fix came out of the review itself: when a published act closes its quotation in the middle of a multi-article insertion, the parser now reopens it, so the remaining articles are not lost.
  - Every amending instruction is logged as applied, failed or unparsed.
  - A failed instruction is itself a candidate fault (F3).

### 2.2 Detectors (`sweep/audit_all.py`)

| Family | What it flags | Raw hits |
|---|---|---:|
| REF | A reference ("članka 12. stavka 3. ovoga Zakona", or to another law in the corpus) to an article, stavak or točka absent from the version in force on the citing date; deleted ("Brisan."); or present at another level | 2,757 |
| F3 | An amending instruction the consolidator could not apply, with a cascade check (were all earlier instructions on that article applied?) | 3,614 |
| F4 | Repeated or skipped article, stavak or točka labels; stavci out of order | 635 |
| F5 | Unbalanced » « or ( ) in text in force; quotations left open in amending acts as published | 979 |
| CIT | Gazette-citation lists "(»Narodne novine«, br. …)" that cite an issue with no act of the law, cite a non-existent issue, misname the law or omit an issue | 602 |
| META | ELI `eli:amends` linking an act to a law that its text does not amend; genuine amendments missing from `amended_by` | 14 |
| STALE | A citation of a repealed law (operative, transitional, or a list mixing old and new law) | 1,779 |
| KUNA | Kuna amounts in text in force after 1 January 2023: statistics only, since the Zakon o uvođenju eura converts them by law | 41 |

Two further checks:

- `sweep/titles.py` and `sweep/title_typos.py` flagged rare word forms in register titles. The 12 confirmed against the printed heading are the TITLE findings.
- `sweep/cit_verify.py` read the titles of all acts in each NN issue cited, to tell a wrong issue apart from an act that our catalogue had not linked.

### 2.3 Triage (`sweep/triage.py`)

Each candidate is checked automatically:

- **REF:** does the reference occur verbatim in a published act of the law? If not, it is ours. When did the target unit last exist?
- **F3:** are the quoted words missing from the article, the whole act, or only the stated unit?

Tiers:

- **A:** live, precise detector, checks passed.
- **B:** needs judgement, or historical.
- **C:** probably an artefact of parsing or consolidation. These are counted and sampled, not read one by one.

CIT candidates whose issue holds no act naming the law at all were promoted to "B+" and read in full.

### 2.4 Review (`sweep/review/`)

- **Packets.** `sweep/review_select.py` wrote 43 batches of about 30 packets. Each packet holds:
  - the candidate;
  - the cited and citing text;
  - the change log of the target article;
  - the ELIs of the law's acts.
- **Reviewers.** Each batch went to a reviewer agent working only from the local cache, with tools to print any act or any consolidated article on any date (`sweep/show.py`).
  - Each verdict is fault, artefact or unclear, with a fault type, severity and explanation.
  - For faults, the evidence must be verbatim quotes from the citing and target acts.
  - `sweep/review/check_verdicts.py` validated every batch file. `make_findings.py` checks each quote against the published text.
- **Pilot.** In a re-review of 16 pilot packets, the reviewers agreed with each other on 15.
- **Recurring decisions.** These were fixed in the guide and applied throughout:
  - A near-miss quote ("ili" for "i", another case ending) makes an instruction unappliable as worded: a clerical fault.
  - Dash items cited by position ("podstavak 2") are common practice, not a fault.
  - A unit found at another level is a fault of type `wrong-unit-level`.
  - When the same amending act renumbers first and words its later instructions consistently, the result is our artefact.

### 2.5 Adjudication and the pre-2000 rule

- **Adjudications** (`sweep/review/adjudications.json`, 39 entries) record where the main session overrode a reviewer or corrected a description or date. In each case the original verdict is kept in the finding.
  - One near-miss quote: "zatočenih ili nestalih" against the base's "zatočenih i nestalih". The reviewer had put it down to line wrapping.
  - One duplicated stavak label.
  - Four ELI-metadata links, made consistent with two other reviewers' verdicts on the same pattern.
  - Four deletions of a točka without renumbering, downgraded to "unclear". A gap in numbering contradicts nothing and keeps existing references valid, and the drafting rules allow it (Pravila, NN 74/15, čl. 66 st. 4; §8.4).
  - Three faults in the *Zakon o trgovini* turned into artefacts. These are references in čl. 59 (two) and čl. 60 to the deleted čl. 58. The Constitutional Court annulled the citing provisions in 2009 (U-I-642/2009, NN 76/09), and our consolidator does not apply Court decisions (§7.2). The two historical findings in the penal provisions čl. 68 and 70 were withdrawn later (see the re-check below).
  - Three faults turned into artefacts because a published correction (ispravak) had already fixed the text.
  - One duplicate label turned into an artefact: the two stavci (6) of *Zakon o Poreznoj upravi* čl. 19. NN 155/23, the public-sector pay act, ended the old stavak 6 from 1 March 2024 (čl. 52 st. 1 t. 4). NN 152/24 then filled the empty slot. Our consolidator applies only a law's own amending acts, so it missed this. The independent cross-check found it (§7.2).
  - Four faults turned into artefacts after the zakon.hr cross-check (§8):
    - Two in the *Zakon o obveznim i stvarnopravnim odnosima u zračnom prometu* (čl. 31.a and čl. 69). NN 134/09 deleted both citing articles in 2009 ("članci od 26. do 31.b", "Članci od 61. do 69."), four years before NN 94/13 deleted the articles they cite. Our consolidator had logged both instructions as unparsed.
    - Two in the *Zakon o zaštiti vojnih i civilnih invalida rata* (čl. 57 and 74). Our base for this law is the 1992 pročišćeni tekst (NN 86/92), which renumbered the articles, but every later amendment cites the law without it and uses the original numbering of NN 33/92. In that numbering the first reference is sound. The second, "članka 8. stavka 1. do 4.", reads "članka 8., stavka 1., točke 1. do 4." in the law itself; the slip is only in the pročišćeni tekst.
  - Two faults turned into artefacts on re-reading for a summary of the top findings: the *Zakon o elektroničkim komunikacijama* čl. 167 references to the deleted čl. 57. Čl. 167 is a kuna-era penal article, and čl. 186 ended it on 1 January 2023 ("Na dan uvođenja eura … prestaju važiti članci 165. do 168."). Its euro twin, čl. 171, lost the same points in NN 45/26. Our consolidator does not apply a law's own clauses that end its articles (§7.2, `sweep/lapsed_check.py`).
  - Four faults turned into artefacts on a re-check of the tax and amendment candidates against the enacted text:
    - *Zakon o kaznenom postupku*, NN 143/12 amending čl. 38 st. 4. The stavak exists in NN 152/08 and was never deleted; only the 2011 pročišćeni tekst (NN 121/11), from which our version was built, leaves out st. 3–4.
    - *Zakon o zaštiti tržišnog natjecanja*, NN 41/21 amending čl. 58 st. 1 t. 15 and after t. 17. NN 80/13 had added t. 14–17; our parser missed them because the opening quote is a plain ".
    - *Zakon o trgovini* čl. 68 and 70. NN 114/11 deleted čl. 58 and in the same act rewrote both hours indents to cite čl. 61 ("Dosadašnji podstavak 7., koji postaje podstavak 8., mijenja se…"); our consolidation changed the wrong indent.
  - The same re-check found the *Zakon o posebnom porezu na luksuzne proizvode* repealed from 1 January 2013 (NN 143/12), whose register title misspells the law (§7.1).
  - Ten dates corrected, the verdict kept: the start of the fault in *Zakon o odvjetništvu* čl. 74.a (1 July 2013, on EU accession), the money-laundering law čl. 106 (1 January 2020), *Zakon o trošarinama* čl. 52 (13 February 2023), *Zakon o strancima* čl. 56 (1 January 2023), *Ovršni zakon* čl. 212 (1 September 2017), *Zakon o lovstvu* čl. 98 st. 1 (2018, not 2026) and *Zakon o državnom inspektoratu* čl. 131 (twice, 1 April 2019); and the end of the two *Zakon o plaćama sudaca* findings (NN 71/23, 1 July 2023, not 2019).
  - Two descriptions corrected, the verdict kept: *Zakon o strancima* čl. 210 st. 5 (the cited čl. 209 st. 5 lists grounds for refusal, not costs, so the reference is meaningless, not off by one) and *Obiteljski zakon* čl. 478 (a procedural list, not a transitional point).
- **The pre-2000 rule.** NN's web text of acts before 2000 is a later transcription. It is hard-wrapped, has OCR slips ("č" for "ć"), and often merges printed paragraphs into one. A pre-2000 fault that rests only on paragraph structure ("article 10 has one stavak, so 'stavak 3' does not exist") or on quote and parenthesis typography was therefore set to "unclear" (36 cases). Faults resting on words, numbers or labels stand.

### 2.6 Certificates

Each verified finding becomes a conjunction of Boolean claims about text constants embedded in Lean. The kernel proves the conjunction by evaluation (`decide +kernel`). For example, for *Zakon o gospodarenju otpadom*:

```lean
theorem S_C5f7f5cd3 :
    anyContains s_gospodarenju_otpadom_2021_2021_07_31_c166.paras (txt! "članka 184. stavak 1. i 2. ovoga Zakona") = true ∧
    s_gospodarenju_otpadom_2021_2021_07_31_c184.hasStavak (txt! "2") = false ∧
    s_gospodarenju_otpadom_2021_2021_07_31_c184.paras.length < 2 := by
  decide +kernel
```

In words: in the version in force from 31 July 2021, članak 166 contains "članka 184. stavak 1. i 2. ovoga Zakona", and članak 184 has no stavak 2 and fewer than two paragraphs. The constants are the articles as consolidated from the listed NN acts, or the blocks of an act as published.

| Certificate type | What the kernel checks | Count |
|---|---|---:|
| `ref_stavak_absent` | The citing article contains the reference; the target article has no stavak (n), but has a točka n where relevant | 85 |
| `unappliable` | The instruction quotes these words; the target unit as in force when it took effect lacks them (and has the near-miss form) | 70 |
| `ref_article_deleted` | The citing text contains the reference; the target article is "Brisan." | 51 |
| `ref_point_absent` | The točka is absent from the cited stavak (and present in the stavak where it actually is) | 39 |
| `cit_wrong_issue` | The citation names issue N/YY; no act title in that issue names the law (under any of its name forms) | 35 |
| `title_slip` | The register title has the slip; the printed heading has the right word and not the slip | 12 |
| `meta_wrong_link` / `meta_missing_link` | The act's first instruction names another instrument, yet `eli:amends` lists the law; or the act's title names the law, yet `amended_by` omits it | 9 + 4 |
| `dup_label`, `dup_article` | An article's stavak labels, or a law's article numbers, contain a repeat | 7 + 2 |
| `cit_nonexistent` | The citation names issue N/YY; N is not among that year's issues | 6 |
| `name_mismatch` | The citing text misnames a law; that law's printed heading has the right name | 6 |
| `quote_closed_mid` | An amending article inserting several articles closes more »…« quotations than it opens | 5 |
| others | `unappliable_unit` 4, `ref_article_absent` 4, `wrong_level` 2 | 10 |

**Uncertified findings (75).** These are mostly typographic F5 findings and F3 or REF findings whose fault does not reduce to a containment claim: a range, a garbled point, a list mixing two laws. They rest on the review alone. Their evidence quotes are still checked verbatim by machine.

**Build.** The build compiles 14 modules and passes. The data constants are `noncomputable def`. They are only reduced by the kernel, and as ordinary definitions they made Lean emit 40–170 MB of C code per module.

## 3. Review results and precision

### 3.1 Outcome

Of 1,274 candidates reviewed, 413 were faults (32 %), 806 artefacts (63 %) and 55 unclear (4 %). The full table per detector category is in the appendix. Condensed:

| Category (tier) | Candidates | Reviewed | Faults | Precision | Est. faults (95 % range) |
|---|---:|---:|---:|---:|---|
| REF dangling (A) | 377 | all | 114 | 30 % | 114 |
| REF deleted (A) | 55 | all | 44 | 80 % | 44 |
| REF misplaced (A) | 54 | all | 30 | 56 % | 30 |
| F3 target absent from article (A) | 245 | all | 56 | 23 % | 56 |
| CIT non-existent issue (A) | 7 | all | 7 | 100 % | 7 |
| CIT issue without act, no act names the law (B+) | 85 | all | 39 | 46 % | 39 |
| CIT misnamed law (B) | 29 | all | 6 | 21 % | 6 |
| META (B) | 14 | all | 13 | 93 % | 13 |
| F5 quote closed mid-insertion (B) | 6 | all | 6 | 100 % | 6 |
| F5 unclosed quote in amending act (B) | 201 | 15 | 9 | 60 % | ≈121 (75–158) |
| F5 quote in text in force (B, C) | 112 | 23 | 19 | 83 % | ≈86 (63–99) |
| F5 parenthesis (B, C) | 660 | 23 | 4 | 17 % | ≈104 (32–273) |
| F4 labels (B, C) | 635 | 107 | 13 | 12 % | ≈71 (32–199) |
| CIT omitted issue (B) | 125 | 15 | 5 | 33 % | ≈42 (22–69) |
| CIT issue without act, an act names the law (C) | 354 | 8 | 1 | 12 % | ≈44 (9–164) |
| REF dangling (B, C) | 1,973 | 23 | 1 | 4 % | ≈71 (14–549) |
| REF deleted / misplaced (B, C) | 298 | 46 | 8 | 17 % | ≈39 (19–111) |
| F3 other categories (B, C) | 3,367 | 118 | 35 | 30 % | ≈253 (110–1,305) |
| STALE (C) | 1,772 | 24 | 3 | 12 % | ≈5 (4–571) |
| **All** | **10,369** | **1,274** | **413** | | **≈1,150 (695–3,816)** |

For sampled categories, the estimate is the faults found in the sample plus the sample's precision times the unreviewed candidates, with a 95 % Wilson interval. The total range adds the per-category bounds, so it is conservative. Its upper end is dominated by three large categories in which the sample found **no** fault, and whose upper bound therefore reflects only the sample size:

- 2,468 unparsed instructions, up to 798;
- 1,492 transitional citations of repealed laws, up to 481;
- 1,402 tier-B dangling references, up to 283.

The lower bound, about 700, is the more informative figure. It says that the 410 verified findings are well under half of what the detectors' candidate pool contains.

### 3.2 Why candidates were rejected

| Cause | Candidates |
|---|---:|
| Consolidation (an earlier amendment not applied by us; an insertion or renumbering missed; an article-range deletion such as "članci 21. do 31." that should also cover 22.a and 23.a, or one left unparsed) | 247 |
| Detector logic (dash items cited by position, which is accepted practice; locator context lost) | 214 |
| Parser (unlabelled stavci; points "a)" read as stavci; article numbers printed oddly) | 164 |
| Scope (the reference is to another law, or to an older law of the same name) | 87 |
| Digitisation (pre-2000 web text: merged paragraphs, OCR) | 60 |
| Catalogue (the cited issue holds a Constitutional Court decision, a correction or an amendment under another title; a correction (ispravak) or a partial repeal made by another law, not applied by us; a pročišćeni tekst used as base whose numbering later amendments do not follow) | 65 |
| Convention (a superseded Uredba omitted from a citation list; deletion without renumbering) | 11 |
| Constitutional Court (the citing provision was annulled; found after the review, §7.2) | 3 |
| Other | 4 |

Most artefacts come from our consolidation of long amendment histories, and the review was needed to separate them. The tier-A precision of 24–31 % for F3 and REF dangling is what a fully automatic report would have got wrong.

### 3.3 Negative results

- **Citations of repealed laws in transitional provisions (STALE transitional, 1,492): 0 of 8 sampled were faults.** "Postupci započeti … dovršit će se prema Zakonu o X (NN …)" is meant to cite the old law. Operative citations (0 of 8) were historical on purpose, for example offences committed under the old Kazneni zakon. Only lists mixing an old law and its replacement under one name were faults (3 of 8).
- **Tier-B dangling references (1,402): 0 of 15.**
  - 8 were references to an EU regulation or another law, read as internal.
  - The rest attached a unit to the wrong article of an enumeration ("članka 5. i 246. stavka 2.") or were not unit references.
- **Instructions the consolidator could not parse (2,479): 0 of 19.** The instruction is fine; our grammar is not.
- **Skipped točke (196): 0 faults.** After adjudication, deletion without renumbering is not counted.

## 4. Verified findings

All 410 findings are in `sweep/findings.json`. Each has:

- where it is;
- its period (first and last date, or "today");
- whether it is live;
- a summary;
- the NN sources;
- verbatim evidence;
- the certificate specification, if any;
- for adjudicated cases, the reviewer's original verdict.

### 4.1 Cross-references (191 findings, 182 live)

| Type | Findings | Live | Certified |
|---|---:|---:|---:|
| Dangling after an amendment (the target was deleted or renumbered and the reference was not updated) | 118 | 115 | 112 |
| Reference to a unit that never existed | 38 | 33 | 34 |
| Wrong unit level (stavak for točka, etc.) | 14 | 14 | 8 |
| Wrong article number (the content shows which article was meant) | 13 | 13 | 13 |
| Other (labels, deleted unit, parenthesis) | 10 | 9 | 10 |

- **Where they sit.** 124 sit in operative provisions and 67 in transitional or final provisions. About a third of the latter (21 of 67) are mandates to adopt implementing regulations "iz članka X. stavka Y.", left behind after the stavak moved.
- **Most findings per law (all kinds):**
  - Zakon o alternativnim investicijskim fondovima, 12;
  - Zakon o tržištu kapitala, 10;
  - Zakon o otvorenim investicijskim fondovima s javnom ponudom, 9;
  - Zakon o obveznim mirovinskim fondovima, 8;
  - six laws with 7 each, among them Zakon o osiguranju, Zakon o trgovačkim društvima and Pomorski zakonik.

  Large financial-market laws amended many times for EU directives dominate.
- **Typical pattern.** An amendment deletes or renumbers points, and the cross-references elsewhere in the law (often in the penal provisions) keep the old numbers.

### 4.2 Amending instructions that cannot be applied (91 findings)

| Type | Findings | Certified |
|---|---:|---:|
| Quoted words not in the stated unit (near-miss quote) | 80 | 71 |
| Unit named at the wrong level | 8 | 4 |
| Other (missing label, misspelt operative verb) | 3 | 1 |

These are faults in amending acts, so "live" does not apply. Where the evident intent is clear, the change was usually made in practice and in commercial consolidations. Read literally, the old words remain. Examples:

- **Wrong word form or punctuation in the quote:**
  - "obveznog liječenje" (Kazneni zakon, NN 144/12);
  - "28. studenog 2002." for "studenoga";
  - "ovoga Zakona" for "ovog Zakona" (Zakon o zračnom prometu);
  - capital letters ("Upravnim sudom", "Triticalle").
- **Amounts printed differently from the base:**
  - "1.000.000,00 kuna" where the base has "1.000 000,00" (Zakon o kaznenom postupku, NN 72/25);
  - "od 5000 do 15.000 DEM" where the base has "5.000" (Zakon o odvjetništvu);
  - "10,000.000,00 kuna" (Opći porezni zakon, NN 114/22).
- **A rate that was never there.** The Zakon o porezu na dohodak amendment NN 114/23 replaces "od 10 %" in čl. 94 st. 2. That stavak reads "od 12%". The cut to 10 % for 2021–2023 was made by a stand-alone article of the amending act (NN 138/20 čl. 18), not in čl. 94, and that article was never repealed, so two provisions now set different rates for the same dividends. This finding was already in the tax study.

### 4.3 Gazette citations (52 findings, 32 live)

There are 41 wrong issues, 7 misnamed laws and 4 omitted issues.

- **Wrong issues.** The commonest cause is a digit slip copied from one law to the next. Every case was checked against the contents of the issue cited.
  - "11/03" for 111/03 appears seven times in five laws.
  - Also: "27/14" for 22/14 (×4), "10/20" for 10/21 (×2), "83/11" for 83/13 (×2), "14/99" for 34/99 (×2), "26/91" for the ZPP (×4).
- **Non-existent issues:** 121/2018, 168/2013 and 250/2014, plus "5 0/20" with a space (Opći porezni zakon, NN 152/24).
- **Misnamed laws:**
  - "Zakon o zaštiti spašavanju" for "Zakon o zaštiti i spašavanju";
  - "Zakona o prijevozu opsnih tvari";
  - "… iz Domovinskog rata i članovima njihovih obitelji" for "članova".

### 4.4 Typography and labels

By fault type there are 33 quotation, 15 label and 5 parenthesis findings. A few of them came in through the REF or F3 detectors.

- **Quotation marks (33).**
  - Five multi-article insertions close the »…« quotation after an earlier article than the last one they insert: Pomorski zakonik twice (NN 146/08, 56/13), Zakon o obveznim mirovinskim fondovima (NN 156/23), Zakon o cestama (NN 144/21) and Stečajni zakon (NN 36/22). A literal reading leaves the last inserted article outside the amendment. Our own parser lost Zakon o obveznim mirovinskim fondovima čl. 126.b this way until it was fixed for the sweep.
  - The rest open twice and close once, or close with » ("»arhitekt»").
- **Labels (15).**
  - Two articles numbered 41 (Zakon o morskim lukama, 1995).
  - Two stavci (4) (Zakon o tržištu toplinske energije čl. 48, 2025).
  - Two stavci (13) (the same law, čl. 53, 2015–2025).
  - A replacement točka printed as "3." instead of "13.".
- **Parentheses (5).**

### 4.5 Metadata and register titles (25 findings, all live)

- **Wrong links (9).** ELI `eli:amends` links nine acts to a law their text does not amend:
  - Uredbe changing excise rates, linked to the Zakon o trošarinama;
  - a Pravilnik o žigu amendment, linked to the Zakon o žigu;
  - an Odluka on health-care financing standards, linked to the Zakon o zdravstvenoj zaštiti;
  - acts linked to the Zakon o lokalnim porezima, the Zakon o proračunu and others.
- **Missing links (4).** Four genuine amendments are missing from their base law's `amended_by`: Zakon o porezu na dohodak NN 32/20, Zakon o Poreznoj upravi, Zakon o tržištu rada, and Zakon o poslovima i djelatnostima prostornog uređenja i gradnje. Anyone following NN's own links gets an incomplete or wrong history.
- **Register titles (12).** Twelve register titles are misspelt.

### 4.6 Substantive findings (9)

These are the findings where the text, read as written, does not work or points to the wrong rule:

- the penal references in Zakon o tržištu kapitala (3);
- Zakon o reviziji čl. 19;
- Zakon o vodama čl. 211;
- Zakon o gospodarenju otpadom čl. 166;
- Zakon o državnim maticama čl. 35;
- two historical references in the Zakon o plaćama sudaca (2017–2023).

All the others are clerical: the intended meaning is clear, but the text as published is wrong.

## 5. Reproduction

```
python -I -X utf8 sweep/catalog.py            # sweep/laws.json
python -I -X utf8 sweep/build_all.py          # sweep/corpus/<law>/versions/*.json
python -I -X utf8 sweep/audit_all.py          # sweep/out/{refs,detect,summary}.json
python -I -X utf8 sweep/triage.py             # sweep/out/candidates.json
python -I -X utf8 sweep/cit_verify.py         # sweep/out/cit_verified.json
python -I -X utf8 sweep/review_select.py      # sweep/review/batch_*.json (review → verdicts/batch_*.json)
python -I -X utf8 sweep/in_force_check.py     # sweep/out/in_force_corrections.json
python -I -X utf8 sweep/court_check.py --all-ui   # sweep/out/court_check_ui.json (Court decisions)
python -I -X utf8 sweep/partial_repeal_check.py   # sweep/out/partial_repeal_check.json
python -I -X utf8 sweep/range_delete_check.py     # sweep/out/range_delete_check.json
python -I -X utf8 sweep/pt_numbering_check.py     # laws built on a pročišćeni tekst the amendments ignore
python -I -X utf8 sweep/lapsed_check.py           # findings resting on an article the law itself ended
python -I -X utf8 sweep/make_findings.py      # sweep/findings.json, sweep/out/verdicts_final.json
python -I -X utf8 sweep/report_tables.py > sweep/out/report_tables.md
python -I -X utf8 crosscheck/zh_all.py [--offline]   # crosscheck/ZAKONHR_ALL.md (§8)
python -I -X utf8 sweep/rank_findings.py      # every finding ranked: sweep/FINDINGS.md, FINDINGS.csv, page/findings.json
```

`sweep/show.py` prints any cached act, or any consolidated article on any date, for checking a finding by hand. `sweep/out/axioms.log` lists the axioms of all 336 theorems. `sweep/court_check.py` (and `--all-ui --fetch`) repeats the check against Constitutional Court decisions and corrections.

## 6. What a certificate does and does not prove

A certificate proves a claim about the embedded text: the reference is there, and the unit is not. It does not prove that the embedded text is what NN published, or that our consolidation is right. Three things support those:

1. Every evidence quote is checked verbatim against the cached NN HTML.
2. Each finding was read by a reviewer against the published acts.
3. The constants name the NN acts they come from, so anyone can compare.

The certificate makes each finding exact and checkable; the review is what establishes that it is a real fault.

## 7. Limitations

1. **Which laws are in force.** The catalogue's repeal scan missed two clause shapes:
   - a law named after a partial repeal of another law ("prestaju važiti članci 48. – 80. Pomorskog zakonika (…) i Zakon o morskim lukama (…)");
   - the 1991 "Zakon o preuzimanju Zakona o X" laws, which are spent once Zakon o X is repealed.

   The improved scan (`sweep/repeals.py`, then `sweep/in_force_check.py`) finds 11 more repealed laws. A third pass finds 4 more whose repealing law misspells their title in NN's register, so the catalogue's exact title match missed it ("Zakon o prestanku važenja Zakona o posebnom porezu na luksuzne proizvoda", NN 143/12): 989 → 974. Rather than rebuild the catalogue under a finished review, the correction is applied afterwards. The 6 findings in those laws (5 of them marked live before) are now historical, and the 99 candidates from them stay in the precision figures. Laws repealed only implicitly (lex posterior) or by an act outside the catalogue may still be counted as in force.
2. **What the consolidator does not apply.**
   - Constitutional Court decisions that annul provisions, corrections (ispravci) and authentic interpretations. A reference to a unit the Court annulled can look valid to us, and a reference made *by* an annulled unit is no longer law. After the review, every finding was checked against these by `sweep/court_check.py`, in two ways:
     - The instruments named in each law's own gazette-citation list were checked.
     - The operative part of every abstract-review decision (U-I-…) published in NN since 1990 was checked: 665 decisions.

     Six findings fell (§2.5): three rested on provisions the Court had annulled, and three on text an ispravak had corrected. Every other hit was a false match on a different article or an older law of the same name. Annulments published outside NN's index titles would not be found this way.
   - Partial repeals made by other laws, such as a pay act ending "članak 19. stavak 6. Zakona o Poreznoj upravi". The independent cross-check against zakon.hr found one such case. `sweep/partial_repeal_check.py` then scanned the 3,518 cached acts of all catalogued laws:
     - it found 133 repeal clauses that name a law with findings;
     - it matched 11 of them to an article of a finding;
     - only that one finding fell; the other hits name older laws of the same name or other paragraphs.

     The 1,156 catalogued acts that are not cached were not scanned.
   - Article-range deletions. `sweep/range_delete_check.py` reads every range deletion in the application logs (45). Seventeen were left unparsed and two were applied without the lettered articles inside the range, leaving articles standing in 12 laws ("članci od 26. do 31.b": 26 to 31.b). Two findings rested on such an article and fell (§2.5); none other does. A range left standing can also hide faults: references to those articles look valid to us.
   - Self-repealing clauses in the base law. Several 2022 laws print their penal articles twice, in kuna and in euro, and end the kuna ones themselves: "Na dan uvođenja eura … prestaju važiti članci 165. do 168. ovoga Zakona" (*Zakon o elektroničkim komunikacijama* čl. 186). The consolidator applies only amending acts, so such articles stay in our versions. `sweep/lapsed_check.py` matches every live finding against clauses of its own law that end the citing article. Six laws have a euro-day clause; only the two ZEK findings rested on such an article, and they fell (§2.5).
   - A pročišćeni tekst used as the base of a law. Later amendments normally cite it, and then follow its numbering. `sweep/pt_numbering_check.py` finds 8 of the 35 such laws with amendments that cite the law without it. Only one, the Zakon o zaštiti vojnih i civilnih invalida rata, ignores it throughout (8 of 8 amendments). Its two live findings fell (§2.5); the other seven laws have no live findings.
   - Some renumbering forms. With the cases above, these are the main source of artefacts (§3.2) and could hide faults behind them.
3. **Pre-2000 texts.** For acts before 2000 we read NN's later web transcription, not the printed gazette. Structure-only and typography faults there are "unclear" by rule.
4. **Sampling.** The B and C categories were sampled with 15 and 8 candidates. Their estimates have wide intervals, and their unreviewed candidates are not findings.
5. **Reviewers.** The reviewers were AI agents following a written guide, reading only the cache. Their agreement on a re-reviewed pilot was 15/16, and their quotes are checked by machine, but a lawyer's reading may differ on edge cases. Examples are when a near-miss quote is a fault and when a gap in numbering is acceptable. Severity ("clerical" or "substantive") is the reviewer's judgement.
6. **Scope.** The sweep covers laws (zakoni) only, not uredbe, pravilnici or odluke. It covers only these drafting-fault kinds. It does not look at logical contradictions between laws, which would need a semantic model like the tax model of the main study.
7. **Nothing has been reported.** None of these findings has been sent to the Hrvatski sabor, the ministries or the NN editors.

## 8. Cross-check against independent sources

NN publishes each law as a base act and a chain of amending acts, so any "current text" is someone's consolidation. Ours could be wrong in the same way as anyone else's, so the live findings were compared with three texts made independently of ours. All web reads obeyed robots.txt, used a generic client name, and were spaced at least 2.2 s apart. Nothing was sent anywhere.

### 8.1 zakon.hr, every live finding (`crosscheck/zh_all.py`, `crosscheck/ZAKONHR_ALL.md`)

zakon.hr is a free private consolidation ("ažurirana 19.11.2026. zaključno sa NN 128/26"). Its robots.txt allows crawling. Its current page of each law with live findings was fetched once (120 pages, 2.5 s apart) and compared finding by finding. Metadata and register-title findings concern NN's own records and were left out.

| Check | Result |
|---|---|
| Live findings compared | 236, of which 222 in laws zakon.hr carries (14 findings in 11 laws it does not carry) |
| Citing side: does zakon.hr print the same faulty words? | **Same in 216 of 222.** The 6 others are not contradictions: in 4 the evidence is in an amending act, not in the text in force (three duplicate-label findings, and one quote whose kuna amounts were later converted to euro); one is an annotation printed only in the 2015 official pročišćeni tekst; and for one law zakon.hr has only the 2021 census act, while ours is the 2011 one. |
| Target side: does zakon.hr agree about the target (deleted, absent, duplicated)? | **Agrees in 156 of 166** that could be checked. 3 large articles could not be located on the page. |

The 7 disagreements on the target side:

- **zakon.hr is stale (2).** It still prints text that NN deleted. *Zakon o biogorivima za prijevoz* čl. 12 was deleted by NN 145/10 ("Naslov iznad članka 12. i članak 12. brišu se."). *Zakon o Državnom sudbenom vijeću* čl. 89 was deleted by NN 80/22 čl. 30 ("Članak 89. briše se."). zakon.hr even labels its old čl. 89 with NN 80/2022. Our findings stand.
- **zakon.hr silently repaired the NN text (4).** It fixed a label printed as "4)" (*Zakon o poslovima i djelatnostima prostornog uređenja i gradnje* čl. 67). It renumbered duplicated stavci (*Zakon o pravnim posljedicama osude* čl. 19; *Zakon o tržištu toplinske energije* čl. 53). In *Zakon o tržištu toplinske energije* čl. 48 it went further: NN 67/25 inserted a new stavak 4 without renumbering the old stavci 4–6, and zakon.hr shows only stavci 1–4. The three old stavci, which no act has deleted, are simply missing. Each repair confirms the defect in the official text; the last one shows how a private reader can end up with a different law.
- **Our check, not the finding (1).** For *Zakon o mirovinskim osiguravajućim društvima* čl. 202 the finding is that "članka 3. točke 72." should be točka 71. zakon.hr shows točka 71 "održivo ulaganje" and točka 72 "rizik održivosti", which agrees with the finding; only the certificate type made the script expect točka 72 to be absent.

Where zakon.hr was right and we were wrong (**4 findings withdrawn**, §2.5):

- It prints *Zakon o obveznim i stvarnopravnim odnosima u zračnom prometu* čl. 31.a as "Brisan.". NN 134/09 deleted "članci od 26. do 31.b", but our consolidator had left that instruction unparsed. A scan of every range deletion (`sweep/range_delete_check.py`, §7.2) then found the second finding in the same law (čl. 69, deleted by the same act) and no other.
- Its text of *Zakon o zaštiti vojnih i civilnih invalida rata* follows the original NN 33/92 numbering. That showed that our base, the 1992 pročišćeni tekst, is numbered differently from what every later amendment uses (§2.5, `sweep/pt_numbering_check.py`).

In no case did zakon.hr show a later NN act that repaired one of our faults.

### 8.2 Regulators' own texts (`crosscheck/regulators/REGULATORS.md`)

For the top findings, the bodies that administer each law were checked for a consolidated text of their own (34 requests).

- **Same fault:** Hrvatska revizorska komora's text of the *Zakon o reviziji* (NN 151/25 applied, čl. 19 st. 2 still cites "4. i 6."); HANFA's redakcijski pročišćeni tekst of the *Zakon o tržištu kapitala* (to NN 123/26: čl. 356, 364 and 371 still cite the deleted čl. 355, and four more ZTK findings are the same); Porezna uprava's text of the *Zakon o porezu na dohodak* (čl. 93 cites "članka 89. stavka 10.", čl. 89 has nine stavci).
- **Differs:** Porezna uprava's text of the *Zakon o Poreznoj upravi* has one stavak 6 in čl. 19. That led to the partial repeal by NN 155/23 and withdrawal of that finding (§2.5).
- **No text published:** the Ministarstvo financija, HAKOM (for the 2022 ZEK), Hrvatske vode and the environment ministry (*Zakon o vodama*, *Zakon o gospodarenju otpadom*), the Fond za zaštitu okoliša, and the agriculture ministry and Hrvatski lovački savez (*Zakon o lovstvu*) link only to NN or publish stale lists.

### 8.3 Official pročišćeni tekstovi in NN

Only four laws with live findings have an official pročišćeni tekst published in NN. One of these repeats our faults in the official consolidation itself: the *Zakon o trgovačkim društvima* (NN 152/11), where čl. 406.a still cites čl. 222 st. 5, and čl. 550.k still cites čl. 550.i st. 7. The pročišćeni tekst of the *Zakon o posebnom porezu na luksuzne proizvode* (NN 136/02), repealed from 2013, repeated the fault of its čl. 8 as well.

### 8.4 Drafting rules, literature and case law ([literature list in the git history](https://github.com/DorianSternVukotic/pregled-hrvatskog-zakonodavstva/blob/1ac15d4c7194def875041276b3a52a72e8e7cc45/ranija-istrazivanja/literature/LITERATURE.md))

- **The drafting rules have no duty to update references.** The Jedinstvena metodološko-nomotehnička pravila (NN 74/15) require renumbering after a stavak is inserted or deleted (čl. 55 st. 2) and after a točka is inserted (čl. 55 st. 4). For a deleted točka they allow either a gap or express renumbering (čl. 66 st. 4). No rule requires an amending act to update references elsewhere in the law to the units it moves or deletes. The EU Joint Practical Guide (18.8) and the German Handbuch der Rechtsförmlichkeit (Rn. 528–529) do. That gap is where the largest group of our findings comes from.
- **Rules the findings break.** Dangling references and references to units that never existed break čl. 39 st. 1 and čl. 43, and in penal provisions čl. 18 st. 2. Near-miss amending instructions break čl. 52; under čl. 61 st. 2 and čl. 65 st. 2 neither an ispravak nor a pročišćeni tekst may cure them. Duplicate labels break čl. 29–30 and čl. 54–55. Quotes closed early break čl. 54 st. 3. Wrong or omitted gazette issues break čl. 51 st. 3. ELI metadata and register titles are governed by no drafting rule.
- **Pročišćeni tekst.** The Odbor za zakonodavstvo issues one "u pravilu" after three amendments (Poslovnik HS čl. 62, Pravila čl. 63 st. 4). This is not a binding duty. A pročišćeni tekst "nije propis" (čl. 63 st. 2) and may not change article numbers (čl. 65 st. 4). The 1992 tekst of the *Zakon o zaštiti vojnih i civilnih invalida rata* (§2.5) predates the rules and renumbered anyway.
- **Zakon o reviziji (finding S-C1eb8afef).** The renumbering in NN 151/25 was lawful and correctly worded. The Government bill fixed stale references in five other articles "radi osiguranja usklađenosti i nomotehničke točnosti", and reprinted the stale čl. 19 st. 2 in its annex of amended provisions, without fixing it.
- **The four točka deletions without renumbering (§2.5)** are allowed by čl. 66 st. 4. They stay "unclear" and are not counted as faults.
- **Constitutional Court.** Two reports to the Sabor (U-X-80/2005, NN 64/06; U-X-1435/2011, NN 37/11) hold that article numbers must not change without express provision, and that no one may correct such slips without express authority. The second report says the rules of the first had been ignored for years, seriously harming the rule of law. U-I-4598/2017 (NN 92/24) annulled a penal provision whose addressees had to guess at the law's real content. U-I-722/2009 (NN 44/11) treats divergent case law as a sure sign of a precision defect. U-I-1397/2015 (NN 104/15) met a duplicate stavak 4 and cited the two as "stavak 4.(1)" and "4.(2)".
- **Literature.** No Croatian study counts drafting faults across the statute book. Đerđa & Antić (2017, *Zbornik PFRi* 38(1)) describe omitted gazette issues and renumbering by a pročišćeni tekst in one law, qualitatively. Šamanić Matijević (2025, doctoral thesis, Rijeka, pp. 186–192) analyses the renumbering rules and the chain effect on references. The nearest counts abroad: 144 citations of repealed articles in Italian law (Colombo, Bernasconi & Ceri 2024, arXiv:2406.14935, not manually verified) and 138 faults in US Title 26 (Lexifina 2026, AI-triaged, not reviewed by a lawyer).
- **Prior notice.** One of our faults had been noticed, and one was caught in the Sabor before it arose:
  - the waste-law fault, by the Split acquittal (`courts/PILOT.md`);
  - the ZEK class of fault, in the Sabor. In the final bill the SDP club asked about the penal points tied to the deleted čl. 56–57, and NN 45/26 čl. 30 deleted them from čl. 171 ("Točke 25. do 29. brišu se."). That fault was caught before it arose. Our two findings on the same points in čl. 167 were withdrawn: čl. 167 is a kuna-era article that čl. 186 ended on 1 January 2023 (§2.5).

  Exact-phrase searches for the other top findings found only the law texts.
- **Abroad.** No other reviewed, corpus-wide count of such faults was found. Germany has two reference points:
  - a private catalogue of errors in federal law (Schmolke, SaDaBa), with references to replaced sections and missed renumbering. More than 100 numbered entries were confirmed; the full count was not;
  - the newest German citation resolver (Darji et al. 2026, arXiv:2605.31338), which leaves repealed or renumbered targets out of its evaluation.

  Official consolidation lags elsewhere too. The UK's backlog of amendments not yet applied on legislation.gov.uk peaked at a little over 160,000. At that point perhaps less than half of revised legislation was up to date (ODI, November 2016). In the US, the Office of the Law Revision Counsel drafts technical bills to update references when it moves provisions within the Code. The Croatian rules give no one that task. Unaided language models are poor at spotting such flaws: six frontier models scored 1.85–10 % on legal-flaw puzzles (Sadler & Sherburn 2025, arXiv:2508.10050).
- **Not reached.** odluke.sudovi.hr, sudskapraksa.csp.vsrh.hr and the Constitutional Court's search disallow crawling and were not searched. IUS-INFO, Informator and RRiF full texts are paywalled. No published Visoki prekršajni sud or Vrhovni sud decision on a penal provision citing a deleted article was found.

### 8.5 What the cross-check does not show

- zakon.hr and the regulators are not authoritative either. Agreement shows only that two independent readings of the same NN acts reach the same text; both could miss an act outside the law's own family, as both texts of the *Zakon o Poreznoj upravi* show.
- The 15 findings in laws zakon.hr does not carry, and the 71 without a checkable target (typography, gazette citations), rest on the review and the certificates alone.

## Appendix: review outcome per detector category

| Tier | Category | Candidates | Reviewed | Fault | Artefact | Unclear | Precision | Est. faults |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| A | CIT nonexistent-issue | 7 | 7 | 7 | 0 | 0 | 100% | 7 |
| A | F3 target absent from the article | 245 | 245 | 56 | 180 | 9 | 23% | 56 |
| A | REF dangling | 377 | 377 | 114 | 232 | 31 | 30% | 114 |
| A | REF deleted | 55 | 55 | 44 | 11 | 0 | 80% | 44 |
| A | REF misplaced | 54 | 54 | 30 | 24 | 0 | 56% | 30 |
| B | CIT misnamed-law | 29 | 29 | 6 | 20 | 3 | 21% | 6 |
| B | CIT omits-earlier-amendment | 125 | 15 (sample) | 5 | 10 | 0 | 33% | ≈42 (22–69) |
| B | F3 not parsed by the consolidator (unverifiable) | 11 | 11 | 0 | 11 | 0 | 0% | 0 |
| B | F3 target absent from the article | 33 | 15 (sample) | 5 | 10 | 0 | 33% | ≈11 (8–15) |
| B | F3 target found outside the stated unit (wrong locator) | 32 | 15 (sample) | 2 | 13 | 0 | 13% | ≈4 (3–8) |
| B | F3 target present elsewhere in the article | 24 | 15 (sample) | 0 | 15 | 0 | 0% | ≈0 (0–2) |
| B | F3 target present up to spacing/punctuation | 27 | 15 (sample) | 6 | 7 | 2 | 40% | ≈11 (8–14) |
| B | F3 pre-checked: operative verb misspelt ('zamjenuju') | 1 | 1 | 1 | 0 | 0 | 100% | 1 |
| B | F3 pre-checked: quoted amount '10,000.000,00 kuna' | 1 | 1 | 1 | 0 | 0 | 100% | 1 |
| B | F3 pre-checked: quoted text capitalised »Članka« | 2 | 2 | 2 | 0 | 0 | 100% | 2 |
| B | F3 pre-checked: new text of OPZ čl. 193 st. 3 unlabelled | 1 | 1 | 1 | 0 | 0 | 100% | 1 |
| B | F3 pre-checked: wrong level word ('dosadašnjeg članka') | 1 | 1 | 1 | 0 | 0 | 100% | 1 |
| B | F4 dup-article | 104 | 15 (sample) | 2 | 13 | 0 | 13% | ≈14 (5–36) |
| B | F4 dup-stavak | 112 | 15 (sample) | 4 | 11 | 0 | 27% | ≈30 (15–54) |
| B | F4 dup-tocka | 74 | 15 (sample) | 2 | 13 | 0 | 13% | ≈10 (4–24) |
| B | F4 skip-tocka | 168 | 15 (sample) | 0 | 13 | 2 | 0% | ≈0 (0–31) |
| B | F4 stavak-order | 79 | 15 (sample) | 1 | 14 | 0 | 7% | ≈5 (2–20) |
| B | F5 paren | 520 | 15 (sample) | 2 | 11 | 2 | 13% | ≈69 (21–193) |
| B | F5 quote | 98 | 15 (sample) | 11 | 4 | 0 | 73% | ≈72 (51–85) |
| B | F5 quote-closed-mid-insertion | 6 | 6 | 6 | 0 | 0 | 100% | 6 |
| B | F5 unclosed-quote-in-amending-act | 201 | 15 (sample) | 9 | 3 | 3 | 60% | ≈121 (75–158) |
| B | META ELI metadata lists this act as amending the law | 10 | 10 | 9 | 1 | 0 | 90% | 9 |
| B | META amends the base act (by title and first instruction) but missing from amended_by | 4 | 4 | 4 | 0 | 0 | 100% | 4 |
| B | REF dangling | 1402 | 15 (sample) | 0 | 15 | 0 | 0% | ≈0 (0–283) |
| B | REF deleted | 27 | 15 (sample) | 3 | 12 | 0 | 20% | ≈5 (4–8) |
| B | REF misplaced | 131 | 15 (sample) | 3 | 12 | 0 | 20% | ≈26 (11–55) |
| B+ | CIT issue-without-act (no act in the issue names the law) | 85 | 85 | 39 | 46 | 0 | 46% | 39 |
| C | CIT issue-without-act (an act in the issue names the law) | 354 | 8 (sample) | 1 | 7 | 0 | 12% | ≈44 (9–164) |
| C | F3 not parsed by the consolidator (unverifiable) | 2468 | 8 (sample) | 0 | 8 | 0 | 0% | ≈0 (0–798) |
| C | F3 target absent from the article | 664 | 8 (sample) | 2 | 5 | 1 | 25% | ≈166 (49–390) |
| C | F3 target found outside the stated unit (wrong locator) | 44 | 8 (sample) | 2 | 6 | 0 | 25% | ≈11 (5–23) |
| C | F3 target present elsewhere in the article | 22 | 8 (sample) | 3 | 5 | 0 | 38% | ≈8 (5–13) |
| C | F3 target present up to spacing/punctuation | 35 | 8 (sample) | 8 | 0 | 0 | 100% | ≈35 (26–35) |
| C | F3 pre-checked: quoted text ends in 'kuna', unit does not | 1 | 1 | 1 | 0 | 0 | 100% | 1 |
| C | F4 dup-stavak | 22 | 8 (sample) | 3 | 5 | 0 | 38% | ≈8 (5–13) |
| C | F4 dup-tocka | 29 | 8 (sample) | 1 | 7 | 0 | 12% | ≈4 (1–11) |
| C | F4 skip-tocka | 28 | 8 (sample) | 0 | 6 | 2 | 0% | ≈0 (0–6) |
| C | F4 stavak-order | 19 | 8 (sample) | 0 | 8 | 0 | 0% | ≈0 (0–4) |
| C | F5 paren | 140 | 8 (sample) | 2 | 6 | 0 | 25% | ≈35 (11–80) |
| C | F5 quote | 14 | 8 (sample) | 8 | 0 | 0 | 100% | ≈14 (12–14) |
| C | REF dangling | 571 | 8 (sample) | 1 | 7 | 0 | 12% | ≈71 (14–266) |
| C | REF deleted | 30 | 8 (sample) | 2 | 6 | 0 | 25% | ≈8 (4–15) |
| C | REF misplaced | 110 | 8 (sample) | 0 | 8 | 0 | 0% | ≈0 (0–33) |
| C | STALE mixed-list | 13 | 8 (sample) | 3 | 5 | 0 | 38% | ≈5 (4–6) |
| C | STALE operative | 267 | 8 (sample) | 0 | 8 | 0 | 0% | ≈0 (0–84) |
| C | STALE transitional | 1492 | 8 (sample) | 0 | 8 | 0 | 0% | ≈0 (0–481) |
| | **all** | 10369 | 1274 | 413 | 806 | 55 | | **≈1151** (695–3816) |

Precision is faults ÷ reviewed (unclear counted as not a fault). Est. faults: for fully reviewed categories, the faults found; for sampled categories, the sample's faults plus its precision times the unreviewed candidates, with a 95 % Wilson interval. Generated by `sweep/report_tables.py`.

