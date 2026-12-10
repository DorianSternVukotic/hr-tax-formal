import HrTax.Model.Tax
import HrTax.Model.ParamsSE

/-!
# One person, five ways to be paid

A person sells work worth `r` a year (what the client pays, VAT aside) and has
business expenses `e`.  The regimes:

* **employee** — the client is an employer with labour cost `r`;
* **paušal obrt** — lump-sum taxation (ZPD čl. 82, Pravilnik čl. 3–5),
  contributions on a fixed basis of 0,4 × average wage (Dopr čl. 68–70);
* **obrt on real income** — books, income tax on receipts − expenses −
  contributions (ZPD čl. 30–32), contributions on a fixed basis of
  0,65 × average wage whatever the income (Dopr čl. 64–67);
* **d.o.o.** — a one-person company; the owner is employed as director at the
  minimum basis for a board member (Dopr čl. 21 st. 2), the company pays profit
  tax (10 % / 18 %, Zakon o porezu na dobit čl. 28) and distributes the rest as
  dividends taxed at 12 % (ZPD čl. 70 st. 19);
* **side paušal** — paušal obrt as a second activity of someone who is
  employed or retired elsewhere: contributions 10 % + 7,5 % on the paušal base
  (Dopr čl. 13 st. 3, čl. 14 st. 2, čl. 185 st. 3), none for a pensioner
  (Dopr čl. 212 st. 3).

Scope: steady state (same receipts every year, so a business above the VAT
threshold is in VAT for the whole year, ZPDV čl. 90 st. 1); resident; no
dependants; earner aged 40 (no youth reduction); default local rates unless
stated.  For VAT-registered businesses selling to consumers at a fixed
VAT-inclusive price, `b2c` strips the VAT out of receipts; for business clients
VAT is neutral and ignored.  Input VAT on expenses is ignored.
-/

namespace HrTax.Model

/-- Monthly contribution basis: average wage × coefficient (hundredths), to the cent. -/
def SEParams.basis (s : SEParams) (k : Int) : Cents := (s.avgWage * k + 50) / 100

/-- Annual contributions of a self-employed person on a fixed monthly basis `b`:
pension 15 % + 5 % (Dopr čl. 13 st. 1 t. 1.2, čl. 17) and health 16,5 %
(čl. 14 st. 1), each rounded to the cent every month. -/
def contribFixed (p : Params) (b : Cents) : Cents :=
  12 * (pct b p.pens1 + pct b p.pens2 + pct b p.health)

/-- Paušal brackets: (upper bound of annual receipts, annual paušal income). -/
def SEParams.brackets (s : SEParams) : List (Cents × Cents) :=
  [(s.top1, s.base1), (s.top2, s.base2), (s.top3, s.base3), (s.top4, s.base4),
   (s.top5, s.base5), (s.top6, s.base6), (s.top7, s.base7)]

/-- Pravilnik čl. 3 st. 1: the paušal income for annual receipts `r`, or `none`
above the top bracket (no longer eligible, ZPD čl. 82 st. 1). -/
def SEParams.pausalBase (s : SEParams) (r : Cents) : Option Cents :=
  (s.brackets.find? (fun b => decide (r ≤ b.1))).map (·.2)

/-- Annual paušal tax (Pravilnik čl. 4 st. 1; ×25 % in assisted areas, čl. 5). -/
def SEParams.pausalTax (s : SEParams) (assisted : Bool) (base : Cents) : Cents :=
  let t := pct base s.pausalRate
  if assisted then pct t s.pausalAssisted else t

/-- Full-time paušalist: take-home after tax and contributions. -/
def SEParams.pausalNet (s : SEParams) (p : Params) (r e : Cents) (assisted := false) : Option Cents :=
  (s.pausalBase r).map fun b => r - e - s.pausalTax assisted b - contribFixed p (s.basis s.kPausal)

/-- Paušal as a second activity: `pensioner` pays no contributions. -/
def SEParams.sideNet (s : SEParams) (pensioner : Bool) (r e : Cents) : Option Cents :=
  (s.pausalBase r).map fun b =>
    r - e - s.pausalTax false b - (if pensioner then 0 else pct b s.pensSecond + pct b s.healthSecond)

/-- Receipts net of VAT when the price `r` is VAT-inclusive. -/
def SEParams.exVat (s : SEParams) (r : Cents) : Cents := r * 10000 / (10000 + s.vatRate)

/-- Obrt on real income: contributions are business expenses (ZPD čl. 32
st. 6); income tax as for any income (čl. 18–19, personal allowance). -/
def SEParams.obrtNet (s : SEParams) (p : Params) (lo hi : Bp) (r e : Cents) : Cents :=
  let inc := r - e - contribFixed p (s.basis s.kObrt)
  inc - p.annualTax inc 40 lo hi 0 0

/-- A sole trader with the same receipts every year, taking paušal whenever it
is allowed; above the VAT threshold: books and VAT. -/
def SEParams.soleTrader (s : SEParams) (p : Params) (lo hi : Bp) (b2c : Bool) (r : Cents) : Cents :=
  match s.pausalNet p r 0 with
  | some n => if r ≤ s.vatThreshold then n else 0
  | none => s.obrtNet p lo hi (if b2c then s.exVat r else r) 0

/-- Profit tax (Zakon o porezu na dobit čl. 28): the rate is set by revenue
and applies to the whole profit. -/
def SEParams.profitTax (s : SEParams) (revenue profit : Cents) : Cents :=
  if profit ≤ 0 then 0
  else pct profit (if revenue ≤ s.profitThreshold then s.profitLow else s.profitHigh)

/-- One-person d.o.o., owner employed as director on the minimum basis, rest
paid out as dividends; a loss is covered by the owner.  Returns the owner's
annual take-home. -/
def SEParams.dooNet (s : SEParams) (p : Params) (lo hi : Bp) (rev e : Cents) : Cents :=
  let g := s.basis s.kDirector
  let h : Household := { gross := g, rates := some (lo, hi) }
  let profit := rev - e - 12 * (g + p.employerHealth g)
  let after := profit - s.profitTax rev profit
  -- a loss has to be covered by the owner (no carry-forward modelled)
  if after ≤ 0 then h.earnerNet p + after else h.earnerNet p + after - pct after s.dividendRate

/-- Employee whose employer spends `r` a year on him (gross + 16,5 % health). -/
def Params.employeeNet (p : Params) (lo hi : Bp) (r : Cents) : Cents :=
  let g := r * 10000 / (12 * (10000 + p.health))
  ({ gross := g, rates := some (lo, hi) } : Household).earnerNet p

end HrTax.Model
