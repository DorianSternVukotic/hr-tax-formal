import HrTax.Text

/-!
# Model kernel: money, rates, parameters

* Money is `Int` eurocents (`Cents`); rates are basis points (`Bp`, 1 % = 100);
  allowance coefficients are tenths (0,5 ↦ 5).
* `Params` holds every number the model takes from the statutes.  The values
  themselves live in the generated `HrTax.Model.Params`, each with a
  provenance theorem tying it to the paragraph it comes from.
-/

namespace HrTax.Model
open HrTax

notation "Cents" => Int
notation "Bp" => Int

/-- `x · r / 10000`, rounded half up to the cent (for `x ≥ 0`). -/
def pct (x : Cents) (r : Bp) : Cents := (x * r + 5000) / 10000

/-! ## Reading numbers as printed in Narodne novine -/

def digitVal (c : Char) : Option Int :=
  if c.isDigit then some ((c.toNat - 48 : Nat) : Int) else none

def parseNat (cs : List Char) : Option Int :=
  if cs.isEmpty then none
  else cs.foldl (fun acc c => acc.bind fun a => (digitVal c).map fun d => a * 10 + d) (some 0)

/-- A Croatian decimal literal (`60.000,00`, `16,5`, `0,7`, `25`) scaled by `10^scale`. -/
def parseDec (t : Text) (scale : Nat) : Option Int :=
  let t := t.filter (· != '.')
  let ip := t.takeWhile (· != ',')
  match t.dropWhile (· != ',') with
  | [] => (parseNat ip).map (· * 10 ^ scale)
  | _ :: fp =>
      if fp.length ≤ scale then
        (parseNat ip).bind fun i => (parseNat fp).map fun f => i * 10 ^ scale + f * 10 ^ (scale - fp.length)
      else none

/-! ## Parameters -/

/-- Statutory parameters of the household model.  Field docs name the source;
the generated provenance theorems check each value against that text. -/
structure Params where
  /-- ZPD čl. 14 st. 1: basic personal allowance, per month. -/
  osnovni : Cents
  /-- ZPD čl. 14 st. 3 r. br. 1: coefficient for a dependent family member. -/
  kDep : Int
  /-- ZPD čl. 14 st. 3 r. br. 2–10: coefficients for the 1st … 9th dependent child. -/
  kChild1 : Int
  kChild2 : Int
  kChild3 : Int
  kChild4 : Int
  kChild5 : Int
  kChild6 : Int
  kChild7 : Int
  kChild8 : Int
  kChild9 : Int
  /-- ZPD čl. 14 st. 3 r. br. 12: invalidity. -/
  kInv : Int
  /-- ZPD čl. 14 st. 3 r. br. 13: 100 % invalidity / care allowance. -/
  kInv100 : Int
  /-- ZPD čl. 19: annual band taxed at the lower rate. -/
  annualBand : Cents
  /-- ZPD čl. 24 st. 3: monthly band for the withholding advance. -/
  monthlyBand : Cents
  /-- ZPD čl. 19.a st. 5: rates when the local unit has adopted none. -/
  defLow : Bp
  defHigh : Bp
  /-- ZPD čl. 46 st. 2: youth reduction, full up to this age … -/
  youthFull : Nat
  /-- … and partial from/to these ages … -/
  youthHalfFrom : Nat
  youthHalfTo : Nat
  /-- … at this share (basis points). -/
  youthHalfShare : Bp
  /-- Zakon o doprinosima čl. 13 st. 1 t. 1.1: pension, first pillar only. -/
  pensOnly1 : Bp
  /-- čl. 13 st. 1 t. 1.2: pension, first pillar for second-pillar members. -/
  pens1 : Bp
  /-- čl. 17 st. 1 t. 1: pension, second pillar. -/
  pens2 : Bp
  /-- čl. 14 st. 1 t. 1: health, paid by the employer on top of gross. -/
  health : Bp
  /-- čl. 21.a st. 1–2: reduction of the first-pillar basis for low wages. -/
  reliefFlat : Cents
  reliefLow : Cents
  reliefHigh : Cents
  reliefSlope : Int
  /-- ZPD čl. 17 st. 1: a dependant's annual receipts may not exceed this
  multiple of the monthly basic allowance. -/
  depLimitMult : Int

end HrTax.Model
