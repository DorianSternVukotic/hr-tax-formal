import HrTax.Model.Regimes

/-!
# Regime arbitrage and cliffs for the self-employed, proved

Year 2025 unless stated; default local rates (20 / 30 %); zero business expenses.

* **Validation.**  The model reproduces the Naredba's own figures: the contribution
  bases for obrt (1.168,70 €), paušal obrt (719,20 €), the maximum basis
  (10.788,00 €) and a director's minimum basis, for 2025 and 2026.  It also gives the
  published monthly contributions: paušal 262,51 € (2025) and 290,98 € (2026), and
  obrt 472,84 € (2026).
* **Regime wedge** (`regime_table_2025`).  For the same 60.000 € of client spend the
  person keeps 34.401 € as an employee, 45.090–45.345 € as a d.o.o. or obrt on books,
  55.770 € as a paušalist, 57.345 € as an employee with a side paušal and 58.920 € as
  a pensioner with a side paušal.  The total levy (tax + contributions) is 42,7 %,
  24,4–24,8 %, 7,1 %, 4,4 % and 1,8 % respectively.
* **VAT/paušal cliff** (`vat_cliff_b2b`, `vat_cliff_b2c`).  The top paušal bracket ends
  exactly at the VAT threshold (60.000,00 €).  One cent more of steady annual receipts
  puts the trader into VAT and books.  Take-home falls by 10.425,14 € when the clients
  are businesses and by 20.025,14 € when they are consumers paying a fixed price.  It
  stays below the 60.000 € level for every receipt up to 73.133,18 € (B2B) or
  91.416,48 € (B2C).
* **Paušal bracket steps** (`pausal_steps`).  Each bracket base is exactly 15 % of the
  bracket's upper bound, so crossing a bound raises the year's tax by 72,00 € to
  192,60 € at once.
* **Profit-tax cliff** (`profit_cliff`).  The rate (10 % or 18 %) is set by revenue and
  applies to the whole profit.  One cent of revenue above 1.000.000,00 € costs the
  owner of a d.o.o. more than 7 % of the company's profit, for every profit level of
  at least 1.000 €.
-/

namespace HrTax.Model.Arbitrage
open HrTax HrTax.Model

/-! ## Validation against the Naredba and the published contribution amounts -/

/-- Naredba o iznosima osnovica za 2025. (NN 137/2024): the model's bases are the
Naredba's own figures. -/
theorem naredba_2025 :
    se2025.basis se2025.kObrt = 116870 ∧ anyContains src_nn_2024_137_obrt_row (txt! "1.168,70") = true ∧
    se2025.basis se2025.kPausal = 71920 ∧ anyContains src_nn_2024_137_pausal_row (txt! "719,20") = true ∧
    se2025.basis se2025.kMax = 1078800 ∧ anyContains src_nn_2024_137_max_monthly (txt! "10.788,00") = true ∧
    se2025.basis se2025.kDirector = 116870 ∧
      anyContains src_nn_2024_137_director_min (txt! "1.168,70") = true := by
  decide +kernel

/-- …and for 2026 (NN 150/2025). -/
theorem naredba_2026 :
    se2026.basis se2026.kObrt = 129545 ∧ anyContains src_nn_2025_150_obrt_row (txt! "1.295,45") = true ∧
    se2026.basis se2026.kPausal = 79720 ∧ anyContains src_nn_2025_150_pausal_row (txt! "797,20") = true ∧
    se2026.basis se2026.kMax = 1195800 ∧ anyContains src_nn_2025_150_max_monthly (txt! "11.958,00") = true ∧
    se2026.basis se2026.kDirector = 129545 ∧
      anyContains src_nn_2025_150_director_min (txt! "1.295,45") = true := by
  decide +kernel

/-- Monthly contributions as published (Porezna uprava paušalist guide, trade
press): paušal 262,51 € (2025), 290,98 € = 119,58 + 39,86 + 131,54 (2026),
obrt on real income 472,84 € (2026). -/
theorem contrib_published :
    contribFixed y2025 (se2025.basis se2025.kPausal) = 12 * 26251 ∧
    contribFixed y2025 (se2026.basis se2026.kPausal) = 12 * 29098 ∧
    (pct 79720 y2025.pens1, pct 79720 y2025.pens2, pct 79720 y2025.health) = (11958, 3986, 13154) ∧
    contribFixed y2025 (se2026.basis se2026.kObrt) = 12 * 47284 := by
  decide +kernel

/-! ## Who keeps what -/

/-- Take-home in 2025 for client spend of 30.000, 45.000 and 60.000 €, as
employee / paušal / obrt on books / d.o.o. / side paušal / pensioner side paušal. -/
theorem regime_table_2025 :
    [3000000, 4500000, 6000000].map (fun r =>
      [y2025.employeeNet 2000 3000 r, (se2025.pausalNet y2025 r 0).getD 0, se2025.obrtNet y2025 2000 3000 r 0,
       se2025.dooNet y2025 2000 3000 r 0, (se2025.sideNet false r 0).getD 0, (se2025.sideNet true r 0).getD 0]) =
    [[1792061, 2629908, 2134474, 2133001, 2864595, 2944920],
     [2616106, 4094988, 3334474, 3321001, 4278750, 4410000],
     [3440131, 5576988, 4534474, 4509001, 5734500, 5892000]] := by
  decide +kernel

/-! ## Paušal brackets -/

/-- Every bracket's paušal income is 15 % of its upper receipts bound (the
"85 % expenses" of Pravilnik čl. 3 st. 1), and the top bound is the VAT threshold. -/
theorem brackets_15pct :
    se2025.brackets.all (fun b => 100 * b.2 == 15 * b.1) = true ∧ se2025.top7 = se2025.vatThreshold := by
  decide +kernel

/-- Tax jump when receipts pass each bracket bound by one cent. -/
theorem pausal_steps :
    [se2025.top1, se2025.top2, se2025.top3, se2025.top4, se2025.top5, se2025.top6].map (fun t =>
      se2025.pausalTax false ((se2025.pausalBase (t + 1)).getD 0) - se2025.pausalTax false ((se2025.pausalBase t).getD 0)) =
    [7200, 8280, 19260, 16920, 18000, 18000] := by
  decide +kernel

/-! ## The 60.000 € cliff -/

theorem base_none (r : Int) (h : (6000000 : Int) < r) : se2025.pausalBase r = none := by
  have h1 : ¬ r ≤ 1130000 := by omega
  have h2 : ¬ r ≤ 1530000 := by omega
  have h3 : ¬ r ≤ 1990000 := by omega
  have h4 : ¬ r ≤ 3060000 := by omega
  have h5 : ¬ r ≤ 4000000 := by omega
  have h6 : ¬ r ≤ 5000000 := by omega
  have h7 : ¬ r ≤ 6000000 := by omega
  simp [SEParams.pausalBase, SEParams.brackets, se2025, List.find?, h1, h2, h3, h4, h5, h6, h7]

/-- Take-home on books never falls when receipts rise (default rates). -/
theorem obrt_mono (r r' : Int) (h : r ≤ r') :
    se2025.obrtNet y2025 2000 3000 r 0 ≤ se2025.obrtNet y2025 2000 3000 r' 0 := by
  have hb : se2025.basis se2025.kObrt = 116870 := by decide +kernel
  have hc : contribFixed y2025 116870 = 511908 := by decide +kernel
  have ha : y2025.allowance 0 0 = 60000 := by decide +kernel
  have hy : y2025.youthShare 40 = 0 := by decide +kernel
  have hband : y2025.annualBand = 6000000 := by decide +kernel
  simp only [SEParams.obrtNet, Params.annualTax, hb, hc, ha, hy, hband, bands, pct, Int.min_def, Int.max_def]
  repeat' split
  all_goals omega

theorem sole_above (b2c : Bool) (r : Int) (h : (6000000 : Int) < r) :
    se2025.soleTrader y2025 2000 3000 b2c r =
      se2025.obrtNet y2025 2000 3000 (if b2c then se2025.exVat r else r) 0 := by
  simp [SEParams.soleTrader, SEParams.pausalNet, base_none r h]

/-- **VAT/paušal cliff, business clients.**  A sole trader with steady receipts
anywhere above 60.000,00 € and below 73.133,19 € takes home less than one with
exactly 60.000,00 €. -/
theorem vat_cliff_b2b (r : Int) (h1 : (6000000 : Int) < r) (h2 : r < 7313319) :
    se2025.soleTrader y2025 2000 3000 false r < se2025.soleTrader y2025 2000 3000 false 6000000 := by
  rw [sole_above false r h1]
  have m := obrt_mono r 7313318 (by omega)
  have k : se2025.obrtNet y2025 2000 3000 7313318 0 < se2025.soleTrader y2025 2000 3000 false 6000000 := by
    decide +kernel
  simp only [Bool.false_eq_true, ite_false]
  omega

/-- **VAT/paušal cliff, consumer clients** (fixed VAT-inclusive prices): the dead
zone runs to 91.416,48 €. -/
theorem vat_cliff_b2c (r : Int) (h1 : (6000000 : Int) < r) (h2 : r < 9141649) :
    se2025.soleTrader y2025 2000 3000 true r < se2025.soleTrader y2025 2000 3000 true 6000000 := by
  rw [sole_above true r h1]
  have hv : se2025.vatRate = 2500 := by decide +kernel
  have hx : se2025.exVat r ≤ se2025.exVat 9141648 := by
    simp only [SEParams.exVat, hv]; omega
  have m := obrt_mono _ _ hx
  have k : se2025.obrtNet y2025 2000 3000 (se2025.exVat 9141648) 0 <
      se2025.soleTrader y2025 2000 3000 true 6000000 := by
    decide +kernel
  simp only [ite_true]
  omega

/-- Size of the cliff and the end of each dead zone. -/
theorem vat_cliff_size :
    se2025.soleTrader y2025 2000 3000 false 6000000 - se2025.soleTrader y2025 2000 3000 false 6000001 = 1042514 ∧
    se2025.soleTrader y2025 2000 3000 true 6000000 - se2025.soleTrader y2025 2000 3000 true 6000001 = 2002514 ∧
    se2025.soleTrader y2025 2000 3000 false 6000000 ≤ se2025.soleTrader y2025 2000 3000 false 7313319 ∧
    se2025.soleTrader y2025 2000 3000 true 6000000 ≤ se2025.soleTrader y2025 2000 3000 true 9141649 ∧
    se2026.soleTrader y2025 2000 3000 false 6000000 - se2026.soleTrader y2025 2000 3000 false 6000001 = 1052750 := by
  decide +kernel

/-! ## The 1.000.000 € profit-tax cliff -/

/-- **Profit-tax cliff.**  For any expenses `e` that leave the d.o.o. a profit
`P` of at least 1.000 € at revenue 1.000.000,00 €, one more cent of revenue
lowers the owner's take-home by more than 7 % of `P`. -/
theorem profit_cliff (e : Int) (hP : 100000 ≤ 100000000 - e - 1633848) :
    7 * (100000000 - e - 1633848) <
      100 * (se2025.dooNet y2025 2000 3000 100000000 e - se2025.dooNet y2025 2000 3000 100000001 e) := by
  have hg : se2025.basis se2025.kDirector = 116870 := by decide +kernel
  have hh : y2025.employerHealth 116870 = 19284 := by decide +kernel
  have hT : se2025.profitThreshold = 100000000 := by decide +kernel
  have hL : se2025.profitLow = 1000 := by decide +kernel
  have hH : se2025.profitHigh = 1800 := by decide +kernel
  have hD : se2025.dividendRate = 1200 := by decide +kernel
  simp only [SEParams.dooNet, SEParams.profitTax, hg, hh, hT, hL, hH, hD, pct]
  repeat' split
  all_goals omega

/-- Examples: profit of 100.000 / 200.000 / 300.000 € at revenue 1.000.000,00 €. -/
theorem profit_cliff_examples :
    [100000000 - 10000000 - 1633848, 100000000 - 20000000 - 1633848, 100000000 - 30000000 - 1633848].map (fun e =>
      se2025.dooNet y2025 2000 3000 100000000 e - se2025.dooNet y2025 2000 3000 100000001 e) =
    [703999, 1407999, 2111999] := by
  decide +kernel

end HrTax.Model.Arbitrage
