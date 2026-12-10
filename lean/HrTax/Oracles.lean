import HrTax.Model.Tax

/-!
# Validation against official worked examples (Porezna uprava)

Each theorem reproduces, to the cent, figures published by the Croatian Tax
Administration.  Sources (fetched 2026-12-03, recorded in `oracles/oracles.json`):

* [PU-T] Tablica koeficijenata i iznosa osnovnog osobnog odbitka … za 2024. g. i 2025. g.,
  https://porezna-uprava.gov.hr/hr/tablica-osobnih-odbitaka-za-2024-g-i-2025-g/4689
* [PU-W] Oporezivanje rada (porezni klin, 2025),
  https://porezna-uprava.gov.hr/hr/oporezivanje-r-ada/4747
* [PU-B] Brošura „Umanjenje mjesečne osnovice", Primjer 1 (JOPPD, siječanj 2024.),
  https://porezna-uprava.gov.hr/hr/brosura-umanjenje-mjesecne-osnovice/7618
* [PU-S] Studenti/učenici, https://porezna-uprava.gov.hr/hr/studenti-ucenici-7911/7911
-/

namespace HrTax.Model.Oracles
open HrTax.Model

/-- [PU-T]: monthly allowance increments for 2024 and 2025, every row of the table
(uzdržavani član, 1.–9. dijete, I, I*), as amount = coefficient × osnovni. -/
theorem allowance_table :
    [y2024.kDep, y2024.kChild1, y2024.kChild2, y2024.kChild3, y2024.kChild4, y2024.kChild5,
      y2024.kChild6, y2024.kChild7, y2024.kChild8, y2024.kChild9, y2024.kInv, y2024.kInv100].map
        (fun k => y2024.osnovni * k / 10) =
      [28000, 28000, 39200, 56000, 78400, 106400, 140000, 179200, 224000, 274400, 16800, 56000] ∧
    [y2025.kDep, y2025.kChild1, y2025.kChild2, y2025.kChild3, y2025.kChild4, y2025.kChild5,
      y2025.kChild6, y2025.kChild7, y2025.kChild8, y2025.kChild9, y2025.kInv, y2025.kInv100].map
        (fun k => y2025.osnovni * k / 10) =
      [30000, 30000, 42000, 60000, 84000, 114000, 150000, 192000, 240000, 294000, 18000, 60000] ∧
    y2024.osnovni = 56000 ∧ y2025.osnovni = 60000 := by decide +kernel

/-- [PU-T] annual column: 9 children in 2025 give 35.280,00 € a year for the 9th child,
and the model's cumulative sum for two children is 0,5 + 0,7. -/
theorem allowance_annual :
    12 * (y2025.osnovni * y2025.kChild9 / 10) = 3528000 ∧
    y2025.allowance 0 2 = 60000 + 30000 + 42000 := by decide +kernel

/-- [PU-W] 2025 example: single employee, 2.000,00 €/month, lower rate 21,2 %:
employee contributions 4.800,00, employer contributions 3.960,00, tax 2.544,00 a year. -/
theorem pu_2025_single_2000 :
    let h : Household := { gross := 200000, rates := some (2120, 3180) }
    12 * y2025.contrib true 200000 = 480000 ∧
    12 * y2025.employerHealth 200000 = 396000 ∧
    h.tax y2025 = 254400 := by decide +kernel

/-- [PU-W] 2025 average-wage example: gross 21.479,76 € a year (1.789,98 €/month),
contributions 4.296,00, dohodak 17.183,76, odbici 7.200,00, osnovica 9.983,76,
porez 2.116,56 (21,2 %), neto 15.067,20, employer contributions 3.544,20. -/
theorem pu_2025_average_wage :
    let h : Household := { gross := 178998, rates := some (2120, 3180) }
    12 * y2025.contrib true 178998 = 429600 ∧
    h.income y2025 = 1718376 ∧
    h.base y2025 = 998376 ∧
    h.tax y2025 = 211656 ∧
    h.disposable y2025 = 1506720 ∧
    12 * y2025.employerHealth 178998 = 354420 := by decide +kernel

/-- [PU-B] Primjer 1, January 2024, lower rate 17,5 %, four employees (JOPPD rows):
(1) bruto 500,00, both pillars: I. stup 30,00, II. stup 25,00, umanjenje 300,00, tax 0;
(2) bruto 250,00: I. stup 0,00, II. stup 12,50, tax 0;
(3) bruto 1.100,00, both pillars: umanjenje 100,00, I. stup 150,00, II. stup 55,00,
    osnovica 335,00, porez 58,63, neto 836,37;
(4) bruto 1.100,00, first pillar only: I. stup 200,00, osnovica 340,00, porez 59,50,
    neto 840,50.  Health 16,5 %: 82,50 (1), 41,25 (2), 181,50 (4). -/
theorem pu_2024_relief_examples :
    y2024.relief 50000 = 30000 ∧ y2024.contrib true 50000 = 3000 + 2500 ∧
      y2024.advance 1750 2500 true 0 0 50000 = 0 ∧
    y2024.contrib true 25000 = 0 + 1250 ∧ y2024.advance 1750 2500 true 0 0 25000 = 0 ∧
    y2024.relief 110000 = 10000 ∧ y2024.contrib true 110000 = 15000 + 5500 ∧
      y2024.advance 1750 2500 true 0 0 110000 = 5863 ∧
      110000 - y2024.contrib true 110000 - y2024.advance 1750 2500 true 0 0 110000 = 83637 ∧
    y2024.contrib false 110000 = 20000 ∧ y2024.advance 1750 2500 false 0 0 110000 = 5950 ∧
      110000 - y2024.contrib false 110000 - y2024.advance 1750 2500 false 0 0 110000 = 84050 ∧
    y2024.employerHealth 50000 = 8250 ∧ y2024.employerHealth 25000 = 4125 ∧
      y2024.employerHealth 110000 = 18150 := by decide +kernel

/-- [PU-S]: a dependant may have at most 3.600,00 € of receipts a year (2025). -/
theorem pu_dependant_limit_2025 : y2025.depLimit = 360000 := by decide +kernel

end HrTax.Model.Oracles
