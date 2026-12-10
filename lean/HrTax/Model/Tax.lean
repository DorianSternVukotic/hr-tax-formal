import HrTax.Model.Params

/-!
# Income tax and employee contributions of a household

Scope (stated, not hidden):
* one earner with a wage (dohodak od nesamostalnog rada) paid in 12 equal
  monthly instalments, resident, no other income, no invalidity;
* the earner claims the spouse and children who qualify as dependants
  (ZPD čl. 14 st. 3, čl. 17 st. 1); dependants' own receipts are student-work
  receipts (ZPD čl. 9 st. 1 t. 6) below the level where the dependant would owe
  tax himself (NN 16/2025: 6 × osnovni + 12 × osnovni = 10.800 € in 2025), so they
  enter household income untaxed;
* gross wage below the maximum contribution basis (set yearly by naredba);
* annual tax per ZPD čl. 18–19 and čl. 46 st. 2 (youth reduction); the monthly
  advance per čl. 24 is modelled separately (`advance`).
-/

namespace HrTax.Model

/-- Coefficient (×10) of the `n`-th dependent child, ZPD čl. 14 st. 3 r. br. 2–11.
For the 10th and later children r. br. 11 reads "progresivno se uvećava za 1,1 …
više u odnosu prema koeficijentu za prethodno dijete"; modelled as +1,1 per child. -/
def Params.kChild (p : Params) : Nat → Int
  | 0 => 0
  | 1 => p.kChild1 | 2 => p.kChild2 | 3 => p.kChild3 | 4 => p.kChild4 | 5 => p.kChild5
  | 6 => p.kChild6 | 7 => p.kChild7 | 8 => p.kChild8 | 9 => p.kChild9
  | n + 1 => p.kChild n + 11

/-- Sum of the coefficients of the first `n` dependent children. -/
def Params.kChildren (p : Params) : Nat → Int
  | 0 => 0
  | n + 1 => p.kChildren n + p.kChild (n + 1)

/-- ZPD čl. 17 st. 1: the annual-receipts ceiling for a dependant. -/
def Params.depLimit (p : Params) : Cents := p.depLimitMult * p.osnovni

/-- ZPD čl. 17 st. 1: receipts `r` (per year) keep the person a dependant. -/
def Params.qualifies (p : Params) (r : Cents) : Bool := decide (r ≤ p.depLimit)

/-- Zakon o doprinosima čl. 21.a: reduction of the monthly first-pillar basis. -/
def Params.relief (p : Params) (g : Cents) : Cents :=
  if g ≤ p.reliefLow then p.reliefFlat
  else if g ≤ p.reliefHigh then (p.reliefSlope * (p.reliefHigh - g) + 5) / 10
  else 0

/-- Employee pension contributions on a monthly gross wage `g` (čl. 13, 17, 21.a). -/
def Params.contrib (p : Params) (pillar2 : Bool) (g : Cents) : Cents :=
  let b1 := max 0 (g - p.relief g)
  if pillar2 then pct b1 p.pens1 + pct g p.pens2 else pct b1 p.pensOnly1

/-- Health contribution paid by the employer on top of gross (čl. 14). -/
def Params.employerHealth (p : Params) (g : Cents) : Cents := pct g p.health

/-- Monthly personal allowance for the earner with `deps` dependent family
members and `kids` dependent children (ZPD čl. 14 st. 1 and 3). -/
def Params.allowance (p : Params) (deps kids : Nat) : Cents :=
  p.osnovni * (10 + p.kDep * deps + p.kChildren kids) / 10

/-- Tax on `base` with the lower rate up to `band` and the higher rate above. -/
def bands (band : Cents) (low high : Bp) (base : Cents) : Cents :=
  pct (min base band) low + pct (max 0 (base - band)) high

/-- Monthly withholding advance (ZPD čl. 24 st. 2–3). -/
def Params.advance (p : Params) (low high : Bp) (pillar2 : Bool) (deps kids : Nat) (g : Cents) : Cents :=
  bands p.monthlyBand low high (max 0 (g - p.contrib pillar2 g - p.allowance deps kids))

/-- The household. -/
structure Household where
  /-- Monthly gross wage of the earner. -/
  gross : Cents
  pillar2 : Bool := true
  age : Nat := 40
  /-- Local rates (ZPD čl. 19.a); `none` = the default rates of st. 5. -/
  rates : Option (Bp × Bp) := none
  /-- Annual receipts of a spouse claimed as dependant, if any. -/
  spouse : Option Cents := none
  /-- Annual receipts of each child. -/
  children : List Cents := []

def Household.low (p : Params) (h : Household) : Bp := (h.rates.map (·.1)).getD p.defLow
def Household.high (p : Params) (h : Household) : Bp := (h.rates.map (·.2)).getD p.defHigh

/-- Qualifying dependent family members and children (ZPD čl. 17 st. 1). -/
def Household.deps (p : Params) (h : Household) : Nat :=
  match h.spouse with
  | some r => if p.qualifies r then 1 else 0
  | none => 0
def Household.kids (p : Params) (h : Household) : Nat := (h.children.filter p.qualifies).length

/-- Annual income (dohodak) of the earner: gross less employee contributions. -/
def Household.income (p : Params) (h : Household) : Cents := 12 * (h.gross - p.contrib h.pillar2 h.gross)

/-- Annual tax base (ZPD čl. 18): income less the annual personal allowance. -/
def Household.base (p : Params) (h : Household) : Cents :=
  max 0 (h.income p - 12 * p.allowance (h.deps p) (h.kids p))

/-- ZPD čl. 46 st. 2: share of the lower-band tax remitted for young earners. -/
def Params.youthShare (p : Params) (age : Nat) : Bp :=
  if age ≤ p.youthFull then 10000
  else if p.youthHalfFrom ≤ age && age ≤ p.youthHalfTo then p.youthHalfShare
  else 0

/-- Annual income tax on annual income `inc` (ZPD čl. 18–19, čl. 46 st. 2). -/
def Params.annualTax (p : Params) (inc : Cents) (age : Nat) (lo hi : Bp) (deps kids : Nat) : Cents :=
  let b := max 0 (inc - 12 * p.allowance deps kids)
  bands p.annualBand lo hi b - pct (pct (min b p.annualBand) lo) (p.youthShare age)

/-- Annual income tax of the earner. -/
def Household.tax (p : Params) (h : Household) : Cents :=
  p.annualTax (h.income p) h.age (h.low p) (h.high p) (h.deps p) (h.kids p)

/-- The earner's annual income after tax. -/
def Household.earnerNet (p : Params) (h : Household) : Cents := h.income p - h.tax p

/-- Annual disposable income of the household: the earner's net plus the
dependants' own (untaxed) receipts. -/
def Household.disposable (p : Params) (h : Household) : Cents :=
  h.earnerNet p + (h.spouse.getD 0 + h.children.sum)

end HrTax.Model
