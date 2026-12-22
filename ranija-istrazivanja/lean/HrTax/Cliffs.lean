import HrTax.Model.Tax

/-!
# Cliffs and marginal-rate anomalies, proved

* **Dependant cliff** (ZPD čl. 14 st. 3 with čl. 17 st. 1): a dependant whose annual
  receipts exceed 6 × osnovni (3.600,00 € in 2025) stops being a dependant for the
  whole year.  One extra cent of the child's (untaxed) student earnings costs the
  household the tax value of the child's allowance: 720 € for one child at the
  default 20 % rate, up to 2.736 € for the fifth child.  The child has to earn that
  much more again before the household is back where it was ("dead zone").
  `dependant_cliff_2025` proves this for every receipt level in the dead zone.
* **Relief phase-out** (Zakon o doprinosima čl. 21.a): between 700 € and 1.300 €
  gross the first-pillar basis reduction is withdrawn at 50 cents per euro, so
  each extra euro of gross raises first-pillar contributions by 1,5 × 15 %.  The
  marginal contribution rate there is 27,5 % (both pillars) or 30 % (first
  pillar only), against 20 % above 1.300 €.
* **Table pattern** (ZPD čl. 14 st. 3 r. br. 11): the coefficient increments of rows
  2–10 are 0,2 … 0,9, but r. br. 11 continues with "1,1 …".
-/

namespace HrTax.Model.Cliffs
open HrTax HrTax.Model

/-- A household with one earner on `g` a month and one child with annual receipts `c`. -/
def hh (g c : Int) : Household := { gross := g, children := [c] }

theorem limit_2025 : y2025.depLimit = 360000 := by decide +kernel

theorem disposable_split (g c : Int) :
    (hh g c).disposable y2025 = (hh g c).earnerNet y2025 + c := by
  simp [Household.disposable, hh]

/-- Above the ceiling the child does not count, whatever its receipts. -/
theorem kids_above (g c : Int) (h : (360000 : Int) < c) : (hh g c).kids y2025 = 0 := by
  have hq : y2025.qualifies c = false := by
    have hn : ¬ (c ≤ (360000 : Int)) := by omega
    simp only [Params.qualifies, limit_2025, decide_eq_false_iff_not]
    exact hn
  simp [Household.kids, hh, hq]

theorem earner_above (c : Int) (h : (360000 : Int) < c) : (hh 200000 c).earnerNet y2025 = 1680000 := by
  unfold Household.earnerNet Household.tax
  rw [kids_above 200000 c h]
  simp only [Household.income, Household.low, Household.high, Household.deps, hh]
  decide +kernel

theorem earner_at : (hh 200000 360000).earnerNet y2025 = 1752000 := by decide +kernel

/-- **Dependant cliff, 2025.**  Earner on 2.000 €/month, default rates 20/30, one
child.  For every annual child income `c` strictly between 3.600,00 € and
4.320,00 €, the household is worse off than if the child had earned exactly
3.600,00 €: more work, less money. -/
theorem dependant_cliff_2025 (c : Int) (h1 : (360000 : Int) < c) (h2 : c < 432000) :
    (hh 200000 c).disposable y2025 < (hh 200000 360000).disposable y2025 := by
  rw [disposable_split, disposable_split, earner_above c h1, earner_at]
  change (1680000 : Int) + c < (1752000 : Int) + 360000
  omega

/-- …and the dead zone ends exactly at 4.320,00 €: from there on the household is
at least as well off as at the ceiling. -/
theorem dead_zone_end (c : Int) (h : (432000 : Int) ≤ c) :
    (hh 200000 360000).disposable y2025 ≤ (hh 200000 c).disposable y2025 := by
  rw [disposable_split, disposable_split, earner_above c (by omega), earner_at]
  change (1752000 : Int) + 360000 ≤ (1680000 : Int) + c
  omega

/-- Loss of household disposable income when the first of `n` dependent children
goes from the ceiling to one cent over it, net of that cent (= dead-zone width). -/
def cliffSize (p : Params) (lo hi : Bp) (g : Cents) (n : Nat) : Cents :=
  let L := p.depLimit
  let h0 : Household := { gross := g, rates := some (lo, hi), children := L :: List.replicate (n - 1) 0 }
  let h1 : Household := { h0 with children := (L + 1) :: List.replicate (n - 1) 0 }
  h0.disposable p - h1.disposable p + 1

/-- Cliff sizes in 2025 for an earner on 5.000 €/month: the household loses the
coefficient of the *last* child, whichever child earned the money —
720 / 1.008 / 1.440 / 2.016 / 2.736 € at the default rates, 828 € … 3.146,40 €
at Zagreb's maximum rates (23 / 33 %). -/
theorem cliff_table_2025 :
    [1, 2, 3, 4, 5].map (cliffSize y2025 2000 3000 500000) = [72000, 100800, 144000, 201600, 273600] ∧
    [1, 2, 3, 4, 5].map (cliffSize y2025 2300 3300 500000) = [82800, 115920, 165600, 231840, 314640] := by
  decide +kernel

/-- 2024: the same cliff at 3.360,00 € (6 × 560): 672 € for one child at 20 %. -/
theorem cliff_2024 : y2024.depLimit = 336000 ∧ cliffSize y2024 2000 3000 500000 1 = 67200 := by
  decide +kernel

/-- Relief phase-out: marginal employee contributions per 100 € of gross are
27,50 € inside 700–1.300 € (both pillars), 30,00 € (first pillar only), and
20,00 € above 1.300 €. -/
theorem relief_marginal_rates :
    y2025.contrib true 110000 - y2025.contrib true 100000 = 2750 ∧
    y2025.contrib false 110000 - y2025.contrib false 100000 = 3000 ∧
    y2025.contrib true 160000 - y2025.contrib true 150000 = 2000 ∧
    y2025.contrib false 160000 - y2025.contrib false 150000 = 2000 := by decide +kernel

/-- Combined effective marginal rate on the monthly wage (contributions + advance,
default rates, no dependants): 42 % at 1.000 € against 36 % at 2.000 €. -/
theorem emtr_inversion :
    let net := fun g => g - y2025.contrib true g - y2025.advance 2000 3000 true 0 0 g
    net 110000 - net 100000 = 5800 ∧ net 210000 - net 200000 = 6400 := by decide +kernel

/-- Monthly and annual bands agree (12 × čl. 24 st. 3 = čl. 19), so withholding
and annual reconciliation use the same schedule in both years. -/
theorem bands_consistent :
    12 * y2024.monthlyBand = y2024.annualBand ∧ 12 * y2025.monthlyBand = y2025.annualBand := by
  decide +kernel

/-- Allowance table pattern: the increments of rows 2–10 run 0,2 … 0,9 (tenths), so
the next increment in sequence would be 1,0; r. br. 11 states 1,1. -/
theorem child_increment_pattern :
    [y2025.kChild2 - y2025.kChild1, y2025.kChild3 - y2025.kChild2, y2025.kChild4 - y2025.kChild3,
      y2025.kChild5 - y2025.kChild4, y2025.kChild6 - y2025.kChild5, y2025.kChild7 - y2025.kChild6,
      y2025.kChild8 - y2025.kChild7, y2025.kChild9 - y2025.kChild8] = [2, 3, 4, 5, 6, 7, 8, 9] ∧
    anyContains src_zpd_2025_01_01_c14_st3 (txt! "uvećava se za 1,1 …") = true := by
  decide +kernel

end HrTax.Model.Cliffs
