# Croatian tax law, formalised: drafting faults, model validation, cliffs and regime arbitrage

*Pregled hrvatskog zakonodavstva, report of 3 December 2026. Research document, not legal advice. Paths starting with `lean/`, `model/`, `oracles/` or `findings/` are inside `ranija-istrazivanja/`; all others start at the repository root.*

## 1. Summary

This project applies to Croatian tax law the approach used on the US Internal Revenue Code: translate the statute into a formal language, then let a proof checker find where the text fails. Every claim below is checked by the Lean 4 kernel on text copied verbatim from Narodne novine.

1. **Corpus.** The project rebuilt the consolidated history of six instruments from the official NN ELI data: the income tax act (ZPD), the general tax act (OPZ), the local taxes act (ZLP), the contributions act (Doprinosi), the income tax bylaw (Pravilnik) and, for §6, the paušal bylaw. Each act's amendments were applied mechanically to its base text: 1,662 amending instructions in all, giving 63 dated versions.
2. **Drafting faults.** The audit found **24 verified drafting faults**, 12 of them still in force. Each one has a kernel-checked certificate in `lean/HrTax/Faults.lean`:
   - a mandate to adopt a bylaw under a paragraph that was deleted (ZPD čl. 93);
   - a mandate pointing to articles that were deleted (ZLP čl. 66);
   - three amendments that literally cannot be applied, which left kuna amounts or a 12 % rate in the text;
   - a wrong gazette citation to an issue that does not exist (NN 121/2018);
   - the official ELI metadata linking the 2020 income tax amendment to the wrong act;
   - typographical and structural defects, four of them in the paušal bylaw and the profit tax act (§3).
3. **Model.** An executable Lean model of the wage earner's income tax and contributions for 2024 and 2025 takes all 30 of its parameters from the statute text. A provenance theorem checks each value against its source paragraph (60 theorems), so a parameter cannot drift from the text it cites.
4. **Validation.** The model reproduces **every** figure in the Tax Administration's published examples to the cent:
   - the allowance table;
   - two 2025 tax-wedge examples;
   - four JOPPD payroll rows from the low-wage relief brochure.
5. **Cliffs.** In 2025, a child or spouse claimed as a dependant who earns one cent over **3.600,00 € a year** costs the household between about 400 € and 3.150 €. The amount depends on the earner's wage, the number of children and the local tax rate. In a "dead zone" of up to that width, extra work leaves the family poorer.
   - Lean proves the dead zone exactly for a reference family: `dependant_cliff_2025` and `dead_zone_end`.
   - An exhaustive cent-level scan finds no other cliff in the wage schedule.
   - The low-wage relief phase-out makes the marginal rate on 700–1.300 € wages (42–46 %) higher than on 1.300–7.000 € wages (36–38 %).
6. **Self-employment and companies** (§6). The model was extended to the paušal obrt, the obrt on books, a one-person d.o.o. and paušal as a side activity, with 29 parameters per year (2025, 2026), each proved against its source. The model reproduces the Naredba's contribution bases and the published monthly contributions. Results:
   - **The levy depends far more on the legal form than on income.** On the same 60.000 € a year of client spend (2025, no expenses), the total of income tax and contributions is 42,7 % for an employee, 24,4–24,8 % for an obrt on books or a d.o.o., 7,1 % for a paušalist, 4,4 % for an employee with a side paušal, and **1,8 % for a pensioner with a side paušal**.
   - **The 60.000 € cliff.** The top paušal bracket ends exactly at the VAT threshold. One cent more of steady receipts costs a paušalist **10.425 €** a year when the clients are businesses, or **20.025 €** when they are consumers. Lean proves that the trader is worse off for *every* receipt up to 73.133 € (B2B) or 91.416 € (B2C).
   - **The 1.000.000 € profit-tax cliff.** One cent of revenue above 1.000.000 € moves the *whole* profit from 10 % to 18 %. The owner loses more than 7 % of the company's profit, proved for every profit of at least 1.000 €; that is 19.970 € at a 30 % margin.

| Layer | Count | Where |
|---|---|---|
| Kernel-checked theorems | 175, using only the standard axioms (`propext`, `Quot.sound`); no `sorry`, no `native_decide` | `lean/` |
| Fault certificates | 24 | `HrTax/Faults.lean` (generated from `audit/findings.json`) |
| Parameter provenance proofs | 60 + 58 | `HrTax/Model/Params.lean`, `HrTax/Model/ParamsSE.lean` (generated from the corpus, the Naredbe and the amending acts) |
| Oracle reproductions | 6 + 3 | `HrTax/Oracles.lean`; `naredba_2025`, `naredba_2026`, `contrib_published` in `HrTax/Arbitrage.lean` |
| Cliff and marginal-rate theorems | 13 | `HrTax/Cliffs.lean` |
| Regime, VAT-cliff and profit-cliff theorems | 11 | `HrTax/Arbitrage.lean` |

## 2. Method

1. **Ingest** (`ingest/`). Acts and their amendments come from narodne-novine.nn.hr: ELI JSON-LD metadata and HTML, fetched at 3 requests/s and cached under `data/`. A title index of all 55,164 acts published from 2008 to 2026 catches amendments that the ELI metadata fails to link.
2. **Consolidate** (`ingest/consolidate.py`). A parser for Croatian amending grammar applies each instruction to the version it amends: locators, "dosadašnji … postaje", global replacements "u određenom broju i padežu", sentence and point operations, structural insertions and deletions.
   - Each instruction is logged as `applied`, `own` (a provision of the amending act itself), `repaired`, `failed` or `unparsed`.
   - Entry-into-force clauses with exceptions ("osim članka …") produce separately dated parts.
   - A literal application that fails is itself evidence of a drafting fault. When the evident intent is unambiguous, the instruction is applied through a logged repair (`ingest/repairs.json`, 6 entries) and kept as a finding.
3. **Audit** (`audit/`). Two tools generate candidates:
   - a cross-reference resolver (`refs.py`) covers 26,643 references in every version. It resolves each to ok, dangling, deleted or misplaced, and they group into 28 distinct candidates;
   - detectors (`detect.py`, 254 raw hits) cover: unappliable amendments; duplicate or out-of-order units; unbalanced quotes or parentheses; malformed labels; kuna amounts after 2023 and prirez after 2024; gazette-citation lists; metadata links.

   Every candidate was checked by hand against the published NN text. Only the confirmed ones are in `audit/findings.json`.
4. **Certify** (`audit/gen_lean_faults.py` → `lean/HrTax/Faults.lean`).
   - Each finding becomes a conjunction of `Bool` claims about embedded text. For example: "the instruction quotes `od 10 %`", "stavak 2 of čl. 94 as in force on 5 Oct 2023 does not contain `od 10 %`", "it contains `od 12%`".
   - The kernel proves each claim by evaluation (`decide +kernel`). Text is stored as explicit character lists (`txt!` literals), so the kernel never decodes UTF-8 byte arrays.
   - This is the same certificate idea as the US project, applied to Croatian text.
5. **Model** (`lean/HrTax/Model/`). Money is integer eurocents; rates are basis points. Parameters are extracted from the statute by `model/gen_params.py` and proved to match their source literal. The model then computes the wage earner's quantities:
   - contributions, including the čl. 21.a low-wage relief;
   - the monthly withholding advance;
   - annual tax, including the youth reduction;
   - household disposable income with dependants.
6. **Validate** against the Tax Administration's own examples (§4), then **search** (§5). A Lean program (`lean/scripts/Scan.lean`) evaluates the net wage at every cent up to 3.000 € and every 10 cents up to 15.000 €, for 12 settings (2 years × 3 rate settings × 2 pension pillars). It also tabulates dependant cliffs for 216 household configurations. The cliffs it finds are then proved as theorems.

## 3. Verified drafting faults

"Live" means the defect is in the text in force today. Theorem names are in namespace `HrTax.Faults`.

| ID | Act, place | What is wrong | Live | Theorem |
|---|---|---|---|---|
| HR-F1-01 | ZPD čl. 93 | The minister must adopt a pravilnik "iz članka 89. stavka 10.", but NN 138/2020 čl. 13 deleted čl. 89 st. 10 (the "znatna odstupanja" mandate). The 2019 amendment updated this very list; the 2020 one did not. | yes, since 2021-01-01 | `HR_F1_01` |
| HR-F1-02 | ZLP čl. 66 st. 1 | Requires pravilnici "iz članka 36. stavka 8., članka 40. stavka 9.", but NN 101/2017 deleted the whole real-estate-tax section, articles 30–40. | yes, since 2017-10-20 | `HR_F1_02` |
| HR-F3-01 | NN 114/2023 čl. 37 → ZPD čl. 94 st. 2 | Orders "od 10 %" to become "od 12 %", but the paragraph said "od 12%" all along. The 2020 global change ("stope od 12%" → "stope od 10%") missed this wording ("stopom predujma … od 12%"). So for **2021–2023 the text taxed dividends from 2001–2004 profits at 12 %**, while the legislator evidently believed it said 10 %. | no | `HR_F3_01` |
| HR-F3-02 | Doprinosi čl. 252.a st. 2 ← NN 114/2023 čl. 25 | The fine reads "od 5.000,00 do 20.000,00" with no currency. The euro conversion quotes "… 20.000,00 kuna", a string that does not exist, so literally the kuna-era amount survives the changeover. | yes | `HR_F3_02` |
| HR-F3-03 | OPZ čl. 132 st. 3 ← NN 114/2022 čl. 2 | Quotes "iznos od 10,000.000,00 kuna" (comma as thousands separator) against "10.000.000,00 kuna" in the text. Literally the threshold stays in kuna, and the 2024 rounding amendment of st. 3 has nothing to act on. | yes | `HR_F3_03` |
| HR-F3-04 | NN 148/2013 čl. 30 → Doprinosi čl. 252.a | Quotes "Članka 248.a" (capital Č) against "članka 248.a". | no | `HR_F3_04` |
| HR-F5-01 | NN 106/2018 čl. 14 → OPZ čl. 66 | Renumbers "stavci 3. do 16." (omitting the old st. 17), then says "Iza dosadašnjeg **članka** 17., koji postaje stavak 18., dodaje se stavak 19." Read literally, this renames an article. | no | `HR_F5_01` |
| HR-F5-02 | NN 106/2018 čl. 46 → OPZ čl. 193 st. 3 | The replacement paragraph is printed without its "(3)" label. Later amendments still address "stavak 3." | yes | `HR_F5_02` |
| HR-F5-03 | NN 22/2012 čl. 8 | Operative verb misspelt "zamjenuju se"; the replacement text "4. i 5«" is missing its dot. | no | `HR_F5_03` |
| HR-F5-04 | NN 18/2011 čl. 19 | »točka 24.b" closes with an ASCII double quote. | no | `HR_F5_04` |
| HR-F5-05 | NN 32/2020 čl. 2 | » … rješenja.“ (mismatched quotation marks). | no | `HR_F5_05` |
| HR-F5-06 | NN 151/2022 čl. 5 | The quotation is never closed (it ends in a table). A parser absorbs the next article heading into ZPD čl. 14. | no | `HR_F5_06` |
| HR-F5-07 | NN 114/2023 čl. 4 | Same defect, in the new ZPD čl. 14 st. 1–3. | no | `HR_F5_07` |
| HR-F5-08 | OPZ čl. 197 st. 1 | A gazette citation in parentheses is never closed. | yes | `HR_F5_08` |
| HR-F5-09 | Doprinosi čl. 217 | The second paragraph is labelled "2)" instead of "(2)". The 2016 amendment of "stavak 2." therefore has no literal target. | yes | `HR_F5_09` |
| HR-F5-10 | NN 152/2024 čl. 29 | Citation "5 0/20." (stray space). | no | `HR_F5_10` |
| HR-F5-11 | ZPD čl. 14 st. 3 r. br. 11, from NN 152/2024 čl. 2 | Regression: "progresivno se uvećava **se** za 1,1 …"; the 2023 text was correct. The row is also obscure: the increments of rows 2–10 are 0,2 … 0,9, yet this row continues with "1,1 …" (`HrTax.Model.Cliffs.child_increment_pattern`). | yes | `HR_F5_11` |
| HR-F5-12 | Pravilnik o paušalnom oporezivanju čl. 3 st. 1 t. 5, from NN 16/2025 čl. 1 | The bracket list ended at t. 5 with a full stop. NN 16/2025 appended t. 6 and t. 7 (the 40–60.000 € brackets) "iza točke 5." without removing it, so the list now stops after t. 5 and continues with two more points. | yes, since 2025-01-31 | `HR_F5_12` |
| HR-F5-13 | NN 114/2023 čl. 8 → Zakon o porezu na dobit čl. 28 t. 1 | "riječima: 1.000.000,00 eura«": the new 10 %-rate ceiling has a closing quote but no opening one. | no | `HR_F5_13` |
| HR-F5-14 | the same instruction | It addresses "članku 28. stavku 1. točki 1.", but čl. 28 has been a single unnumbered paragraph since NN 115/2016. The 2020 and 2022 amendments address it correctly as "članku 28. točki 1.". | no | `HR_F5_14` |
| HR-F5-15 | Zakon o porezu na dobit čl. 28 t. 2, from NN 114/2022 čl. 7 | It replaced »jednaki ili veći od 7.500.000,01 kuna« (without the full stop) with »veći od 995.421,06 eura.« (with one), so the point has ended "eura.." ever since, today "veći od 1.000.000,00 eura..". | yes, since 2023-01-01 | `HR_F5_15` |
| HR-CIT-01 | NN 138/2020 čl. 17 st. 2–3 | Cites the income tax act as amended in "121/18." No issue 121 exists in 2018 (the year has 120 regular issues); the amendment is NN 121/2019. | no | `HR_CIT_01` |
| HR-META-01 | ELI metadata, NN 32/2020 | The 2020 income tax amendment is recorded as amending Zakon o lokalnim porezima and is missing from the income tax act's `amended_by`. Anyone consolidating from the official metadata loses the amendment to ZPD čl. 31, 43, 54 and 55. | yes | `HR_META_01` |
| HR-META-02 | ELI metadata, NN 5/2020 | A municipal decision (Općina Gorjani) is recorded as amending the state Zakon o lokalnim porezima. | yes | `HR_META_02` |

Repairs applied in the consolidation for evident intent (each logged as `repaired`): F5-01, F5-02, F5-03, F3-02, F3-03, F3-04.

## 4. Model and validation

**Scope:**
- One resident employee paid 12 equal monthly wages and no other income.
- Dependants (spouse, children) whose own receipts are student-work receipts.
- Gross below the maximum contribution basis.
- 2024 and 2025 law. ZPD has not been amended since NN 152/2024, so the 2025 parameters are those in force today.

**Not modelled here:** capital income other than dividends (self-employment, the lump-sum regime and the d.o.o. owner are in §6), pensions, invalidity, the area-based reductions in čl. 24 st. 5 and čl. 46 st. 1, and splitting a dependant's allowance between parents.

**Parameters (2025):**
- osnovni osobni odbitak 600 €;
- coefficients 0,5 / 0,5, 0,7, 1,0, 1,4, 1,9, 2,5, 3,2, 4,0, 4,9 / 0,3 / 1,0;
- bands 60.000 € a year and 5.000 € a month;
- default rates 20 / 30 %;
- youth relief 100 % up to 25 and 50 % from 26 to 30;
- pension contributions 15 + 5 % or 20 %, health 16,5 %;
- relief 300 € up to 700 €, then 0,5 × (1.300 − gross);
- dependant ceiling 6 × osnovni.

In 2024 the allowance was 560 € and the bands 50.400 / 4.200 €.

**Oracles** (`HrTax.Model.Oracles`, sources in `oracles/oracles.json`). All are reproduced exactly:

| Source | Reproduced |
|---|---|
| PU allowance table 2024 and 2025 | all 12 increment rows × 2 years, and the annual column |
| PU tax wedge 2025: single, 2.000 €/month, 21,2 % | contributions 4.800,00; employer 3.960,00; tax 2.544,00 |
| PU tax wedge 2025: average wage 21.479,76 €/year | contributions 4.296,00; dohodak 17.183,76; osnovica 9.983,76; tax 2.116,56; neto 15.067,20; employer 3.544,20 |
| PU brochure, low-wage relief, Primjer 1 (Jan 2024, 17,5 %) | four JOPPD rows: relief, I and II pillar, health, tax 58,63 / 59,50, neto 836,37 / 840,50 |
| PU student page | dependant ceiling 3.600,00 € |

Validation also caught an error in this project's own Pravilnik consolidation. The new table in NN 16/2025 gives the student-work exemption as a coefficient (6,0 × osnovni) and no longer prints an amount. The consolidator left the old "15.000,00" column in place. The model does not depend on that figure, and the Pravilnik is listed as unverified in §6.

## 5. Cliffs and marginal rates

### 5.1 The dependant cliff (ZPD čl. 14 st. 3 + čl. 17 st. 1)

The rule:
- A person counts as a dependant only if all their receipts in the year stay at or below 6 × osnovni: 3.360 € in 2024, 3.600 € in 2025. Student-work receipts count. Child benefit, scholarships and the other items listed in čl. 17 st. 2 do not.
- Crossing the ceiling by any amount cancels the dependant's allowance for the whole year (čl. 17 st. 6–7).

The effect:
- The earner loses the coefficient of the **last** child in the order, whichever child earned the money.
- The household loses that allowance times the earner's marginal tax rate.
- The child is not taxed on student earnings in this range, so every euro of the loss must be earned back.

**Proved** (`HrTax.Model.Cliffs`), for an earner on 2.000 €/month with one child in 2025 at the default rates:
- `dependant_cliff_2025`: for every child income above 3.600,00 € and below 4.320,00 €, household disposable income is **lower** than at exactly 3.600,00 €;
- `dead_zone_end`: from 4.320,00 € on, it is at least as high.

**Cliff size** (loss for one extra cent, which is also the width of the dead zone), from `findings/cliffs.json`. Each cell lists the cliff for 1, 2, 3, 4 and 5 children; the earner's wage is gross per month:

| Earner's wage | 2025, default rates 20/30 % | 2025, Zagreb maximum 23/33 % | 2024, default rates 20/30 % |
|---|---|---|---|
| 1.000 € | 534 / 0 / 0 / 0 / 0 | 614 / 0 / 0 / 0 / 0 | 630 / 0 / 0 / 0 / 0 |
| 2.000 € | 720 / 1.008 / 672 / 0 / 0 | 828 / 1.159 / 773 / 0 / 0 | 672 / 941 / 883 / 0 / 0 |
| 5.000 € | 720 / 1.008 / 1.440 / 2.016 / 2.736 | 828 / 1.159 / 1.656 / 2.318 / 3.146 | 672 / 941 / 1.344 / 1.882 / 2.554 |
| 8.000 € | 1.080 / 1.512 / 1.536 / 2.016 / 2.736 | 1.188 / 1.663 / 1.752 / 2.318 / 3.146 | 1.008 / 1.411 / 2.016 / 2.371 / 2.554 |

`cliff_table_2025` proves the 5.000 € rows. A spouse claimed as a dependant gives the same cliff as one child.

Three properties stand out:
- **The cliff grows with family size.** In a five-child family, a child must earn 2.736 € more before the household recovers.
- **The cliff grows with the earner's income,** because the lost allowance is taxed at the earner's highest marginal rate. A 3.600,01 € student summer job costs a family on 8.000 € a month 1.080 €, but costs one on 2.000 € a month 720 €.
- **The two ceilings coincide.** Since NN 16/2025, the bylaw sets the student-work exemption with the same multiplier (6,0 × osnovni) as the dependant ceiling. The Tax Administration's student page quotes a 12.000 € tax-free amount without a year; either way, the student owes no tax inside the dead zone.

### 5.2 The relief phase-out (Doprinosi čl. 21.a)

Between 700 € and 1.300 € gross, the first-pillar basis reduction shrinks by 0,50 € for each euro earned:
- Marginal employee contributions in that band are 27,5 % (both pillars) or 30 % (first pillar only), against 20 % above 1.300 € (`relief_marginal_rates`).
- Combined with the tax advance at the default rates, the effective marginal rate is **42 % at 1.000 € against 36 % at 2.000 €** (`emtr_inversion`). With only the first pillar it is 44 %, the same as for wages above about 7.000 €, where the higher tax band starts.

| Monthly gross | EMTR at 2025 default rates (both pillars / first pillar only) |
|---|---|
| up to 700 € | 20 % / 20 % |
| 700–1.300 € | 42 % / 44 % |
| 1.300–7.000 € | 36 % / 36 % |
| above about 7.000 € (taxable base above 5.000 €) | 44 % / 44 % |

This is a design property, not a drafting fault: the relief is targeted, and pension rights are still computed on the unreduced basis (čl. 21.a st. 7). Its cost is that low-wage workers keep less of a raise than middle earners do.

### 5.3 What is not there

- **The wage schedule is monotone.** Across all 12 settings, the employee's net monthly wage never falls by more than one cent between consecutive scan points. The scan covers every cent to 3.000 € and every 10 cents to 15.000 € (`findings/mono.json`, 0 dips over 1 cent).
- The one-cent dips (about 10,000 per setting with both pillars) are rounding artefacts. They occur where the separately rounded contribution and tax both step up on the same cent.
- The relief is continuous at 700 € and at 1.300 €.
- Monthly and annual bands agree in both years (`bands_consistent`), so withholding and annual reconciliation use the same schedule.

## 6. Self-employment, the paušal regime and the one-person company

### 6.1 Model

`HrTax/Model/Regimes.lean`. A person sells work for which the client pays `r` a year. Five ways to be paid:

| Regime | Income tax | Contributions |
|---|---|---|
| Employee | wage tax (§4); the employer's cost is `r` = gross + 16,5 % health | 20 % pension on gross, with the čl. 21.a relief |
| Paušal obrt (ZPD čl. 82, Pravilnik čl. 3–5) | 12 % of a fixed bracket amount, 1.695–9.000 € | fixed: 36,5 % of 0,4 × average wage (Dopr čl. 68–70) |
| Obrt on books (ZPD čl. 30–32) | wage-tax schedule on receipts − expenses − contributions | fixed: 36,5 % of 0,65 × average wage (Dopr čl. 64–67), **whatever the income** |
| d.o.o., owner as director | profit tax 10 % / 18 % (čl. 28); dividends 12 % (ZPD čl. 70 st. 19); wage tax on the salary | on a salary at the board-member minimum, 0,65 × average wage (Dopr čl. 21 st. 2) |
| Side paušal (employed or retired elsewhere) | as paušal | 10 % + 7,5 % of the bracket amount (Dopr čl. 13 st. 3, 14 st. 2, 185 st. 3); **none for a pensioner** (čl. 212 st. 3) |

**Parameters** (`model/gen_se_params.py` → `HrTax/Model/ParamsSE.lean`). There are 29 per year, each with a provenance theorem. They come from:
- the consolidated Doprinosi, ZPD and Pravilnik o paušalnom oporezivanju;
- the yearly Naredba (average wage 1.798 € for 2025, 1.993 € for 2026);
- for the two acts not consolidated here, the amending provisions that last set the values: VAT threshold 60.000 € (NN 152/2024 čl. 17), profit tax rates and the 1.000.000 € threshold (NN 115/2016, 138/2020, 114/2023), the 25 % VAT rate (NN 73/2013).

**Validation.** The model reproduces:
- the Naredba bases: 1.168,70 / 719,20 / 10.788,00 € for 2025, 1.295,45 / 797,20 / 11.958,00 € for 2026 (`naredba_2025`, `naredba_2026`);
- the published monthly contributions: paušal 262,51 € (2025), paušal 290,98 € = 119,58 + 39,86 + 131,54 (2026), and obrt 472,84 € (2026) (`contrib_published`).

One residual: for the 2025 obrt the model gives 426,59 € and one adviser's table gives 426,58 €. The first-pillar amount is 15 % × 1.168,70 = 175,305 €. It rounds half-up to 175,31; a float-based calculator rounds it down. No official 2025 obrt figure was found to settle it.

**Scope.**
- Steady state: the same receipts every year, so above 60.000 € the trader is in VAT for the whole year.
- No business expenses, no input VAT, no loss carry-forward.
- No dependants; earner aged 40; default local rates unless stated. 2026 uses the 2025 tax law (unchanged) with the 2026 bases.
- The d.o.o.'s accounting and other running costs are ignored; they would favour the obrt.
- The employee column stops where the wage would pass the maximum contribution basis.

### 6.2 Who keeps what

Take-home in 2025 at default rates, with no expenses (`regime_table_2025` proves the 30, 45 and 60 thousand rows; the rest are from `findings/regimes.json`):

| Client spend a year | Employee | Paušal | Obrt on books | d.o.o. | Side paušal | Pensioner, side paušal |
|---|---|---|---|---|---|---|
| 30.000 € | 17.921 | 26.299 | 21.345 | 21.330 | 28.646 | 29.449 |
| 45.000 € | 26.161 | 40.950 | 33.345 | 33.210 | 42.788 | 44.100 |
| 60.000 € | 34.401 | **55.770** | 45.345 | 45.090 | 57.345 | **58.920** |
| 60.000,01 € … 80.000 € | 34.401 … 45.389 | not allowed | 45.345 … 60.577 | 45.090 … 60.930 | not allowed | not allowed |
| 150.000 € | 80.263 | — | 109.577 | 116.370 | — | — |

The total levy at 60.000 € is 42,7 % for the employee, 24,4 % for the obrt on books, 24,8 % for the d.o.o., 7,1 % for the paušalist, 4,4 % with a side paušal and 1,8 % for a pensioner.

What drives the gaps:
- **Contributions** are a fixed amount for the paušalist (3.150 € a year in 2025, 3.492 € in 2026) and for the obrt on books (5.119 € and 5.674 €). The employee pays 36,5 % of the wage. Neither self-employed regime has any annual top-up for higher income: Dopr čl. 64–67 have none, and the higher bases of čl. 203 are optional. At 150.000 € the obrt pays 3,4 % in contributions.
- **The paušal base** is 15 % of the bracket's upper bound (`brackets_15pct`), whatever the actual costs. For a service business with few costs, that means 85 % of receipts escape tax.
- **A side paušal** pays contributions only on that 15 % base, at reduced rates. A pensioner pays none, so the only levy is 12 % × 15 % = 1,8 % of receipts.
- **d.o.o. versus obrt on books.** At default rates the obrt is better below 15.870 € and from 28.160 € to 76.150 €; the d.o.o. is marginally ahead in between and clearly ahead above 76.160 €. At Zagreb's maximum rates the d.o.o. is ahead from 15.950 €. The gap at 150.000 € is 6.793 €.

Nothing in ZPD čl. 29 or čl. 82 ties the paušal regime to having more than one client. The tax law itself has no "disguised employment" test. A person who would cost an employer 60.000 € keeps 21.369 € more a year (+62 %) by invoicing the same work as a paušal obrt.

### 6.3 The 60.000 € cliff

The paušal brackets end at 60.000,00 € (`brackets_15pct`: top bound = VAT threshold, ZPDV čl. 90 st. 1). Above it, the trader must keep books (ZPD čl. 82 st. 1, 8–9) and charge VAT. **Proved** in `HrTax.Model.Arbitrage`:

| | 2025 default | 2025 Zagreb 23/33 | 2026 default |
|---|---|---|---|
| Loss at 60.000,00 → 60.000,01 €, business clients | **10.425 €** | 11.856 € | 10.528 € |
| Worse off than at 60.000 € until receipts reach | **73.133 €** | 75.856 € | 73.200 € |
| Loss, consumer clients (fixed VAT-inclusive prices) | **20.025 €** | 21.096 € | 20.128 € |
| Worse off until | **91.416 €** | 94.820 € | 91.500 € |

- `vat_cliff_b2b` and `vat_cliff_b2c` hold for *every* receipt between the threshold and the end of the dead zone, not just sampled points. They rest on `obrt_mono` (take-home on books never falls as receipts rise) and `base_none` (no bracket above 60.000 €).
- `vat_cliff_size` gives the one-cent losses and the dead-zone ends.

The obrt on books pays about 1.970 € a year more in contributions than the paušalist, and income tax on the 85 % that paušal leaves untaxed. A trader with 60.000 € of steady demand has every reason to stop invoicing at 60.000 €, split the work with a family member, or defer income.

Within the paušal regime the brackets are small steps of the same kind. Passing a bracket bound by one cent raises the year's tax by 72,00 / 82,80 / 192,60 / 169,20 / 180,00 / 180,00 € (`pausal_steps`).

An adjacent drafting point is ZPD čl. 82 st. 10. If the VAT condition is met during a month, paušal applies "do kraja mjeseca u kojem je isti ispunjen, osim u slučaju ispunjenja uvjeta tijekom zadnjeg mjeseca". Read with the main rule, the exception has no defined consequence: in December the main rule already runs paušal to year-end. The Pravilnik (čl. 4 st. 9) fills the gap by switching to books from the day the condition is met. This is ambiguity, not a fault with a certificate.

### 6.4 The 1.000.000 € profit-tax cliff

Zakon o porezu na dobit čl. 28 sets the rate by **revenue**, 10 % up to 1.000.000,00 € and 18 % above, and applies it to the **whole** profit. `profit_cliff` proves: for every level of expenses that leaves a profit P ≥ 1.000 €, one cent of extra revenue lowers the owner's take-home by more than 7 % of P. It is 8 % × (1 − 12 % dividend tax) = 7,04 % of P, less rounding.

| Profit margin | Loss for 1 cent of revenue (2025) | Revenue needed to recover |
|---|---|---|
| 5 % | 2.370 € | 1.065.681 € |
| 10 % | 5.890 € | 1.081.621 € |
| 20 % | 12.930 € | 1.089.591 € |
| 30 % | 19.970 € | 1.092.248 € |
| 40 % | 27.010 € | 1.093.576 € |

(Expenses proportional to revenue; from `findings/regimes.json`. `profit_cliff_examples` proves the loss for profits of 100.000 / 200.000 / 300.000 €: 7.040 / 14.080 / 21.120 €, less one cent.) The threshold invites splitting a business across two companies, or pushing revenue into the next period.

### 6.5 How relevant is this?

- The **wedge** between employee and paušalist and the **60.000 € cliff** are known in Croatian practice. The many "IT paušalisti", and the debate before the 2024 and 2025 reforms, are about exactly this. What the formal model adds is exact, proved numbers: the size of the cliff and where the dead zone ends, for every amount, not for a worked example.
- The **pensioner side-paušal rate of 1,8 %** follows directly from Dopr čl. 212 st. 3 combined with the 15 % base. It is legal and intended as a pensioner-friendly rule, but it is the lowest levy on earned income anywhere in the system, about a twentieth of an employee's.
- The **profit-tax cliff** is a structural design choice with no taper. A two-band rate on the whole profit by revenue is unusual; most systems tax marginally.
- The four new **drafting faults** (§3, F5-12 to F5-15) are cosmetic. That the two most recent profit-tax amendments both carry visible defects in the same article is a small signal about how they were drafted.

## 7. Unverified candidates and limitations

- **Pravilnik o porezu na dohodak.** 26 cross-reference candidates and several kuna/prirez hits remain, for example:
  - čl. 88 → 79 st. 13;
  - čl. 23 → deleted čl. 31;
  - kuna amounts in čl. 6 and čl. 95;
  - a mixed "60.600,00 kuna … 3.360,00 eura." in the article on student withholding.

  The Pravilnik's consolidation is incomplete (108 instructions unparsed, 34 failed), so these are leads, not findings.
- **Unapplied instructions in the four core acts:** 27 (1 ZPD, 7 OPZ, 5 ZLP, 14 Doprinosi), listed in each `corpus/<act>/log.json`.
  - The ZPD one is finding F3-01.
  - The rest are mostly instruction forms the parser does not handle yet: heading operations, label insertion and deletion, multi-point locators.
  - Some may be further faults. Doprinosi čl. 217 st. 2 is one (F5-09). The deletions of the "(1)" label in čl. 65 and čl. 81 failed and deserve a manual look.
- **Third-party texts are not law.** The zakon.hr consolidation differs from the official text in several places, for example Doprinosi čl. 219 "poduzetničkoj plaći" (changed by NN 143/2014). The Tax Administration's allowance table prints the 7th–9th child rows as "(D1)".
- **Model scope** is as stated in §4. The cliff findings depend only on ZPD čl. 14, 17 and 19 and on the dependant's receipts being untaxed in the dead zone. That holds for student work under NN 16/2025, where the student's own tax starts only above 6 × osnovni plus their own annual allowance.
- **Trust.** The Lean proofs establish the stated property of the embedded text. Whether that text is faithful to Narodne novine rests on the ingest code. The generators keep that step small and auditable: they copy paragraphs verbatim, with ELI and version date in each docstring.

## 8. Reproduce

```
cd pregled-hrvatskog-zakonodavstva
# corpus (needs network on first run; cached afterwards)
python -I -X utf8 ingest/build.py zpd 2016/115/2525 2020/32/692        # likewise opz, zlp, doprinosi, pravilnik-pd
python -I -X utf8 audit/refs.py; python -I -X utf8 audit/group_refs.py; python -I -X utf8 audit/detect.py
# certificates and model parameters
python -I -X utf8 audit/gen_lean_faults.py
python -I -X utf8 ingest/build.py pausal 2020/1/1 2021/1/6 2022/156/2543 2023/15/282 2024/1/4 2025/16/149
python -I -X utf8 ranija-istrazivanja/model/gen_params.py; python -I -X utf8 ranija-istrazivanja/model/gen_se_params.py
cd ranija-istrazivanja/lean && ~/.elan/bin/lake build                                     # about 1 minute; checks all 175 theorems
~/.elan/bin/lake env ~/.elan/bin/lean --run scripts/Scan.lean ../findings   # wage scans, about 30 s
~/.elan/bin/lake env ~/.elan/bin/lean --run scripts/ScanSE.lean ../findings # regime scan, seconds
```

Toolchain: Lean 4 v4.35.0, core library only. Python is the standard library only.

## 9. Disclosure

The live findings are F1-01, F1-02, F3-02, F3-03, F5-02, F5-08, F5-09, F5-11, F5-12, F5-15, META-01 and META-02. They are minor individually, but several affect legal certainty: two bylaw mandates point to deleted provisions, and two penalty or threshold amounts are still in kuna if read literally. The natural recipients would be:
- the Ministry of Finance, for the next ZPD, OPZ and Doprinosi amendments;
- Narodne novine, for the ELI metadata.

Whether and how to send them is the owner's decision. Nothing has been sent.
