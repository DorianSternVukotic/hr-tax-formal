import HrTax.Model.Basic

/-!
# Parameters of the self-employment and company regimes

Amounts in eurocents, rates in basis points (1 % = 100), contribution
coefficients in hundredths (0,65 = 65).
-/

namespace HrTax.Model

structure SEParams where
  /-- Prosječna plaća for the year (Naredba, Dopr čl. 7 t. 39). -/
  avgWage : Cents
  /-- Dopr čl. 66 st. 1 t. 1: obrt on real income. -/
  kObrt : Int
  /-- Dopr čl. 70: paušal obrt (main activity). -/
  kPausal : Int
  /-- Dopr čl. 21 st. 2: minimum basis of a full-time employed board member. -/
  kDirector : Int
  /-- Dopr čl. 205: maximum monthly basis. -/
  kMax : Int
  /-- Dopr čl. 13 st. 3 t. 1 and čl. 14 st. 2: pension and health rates on the
  annual basis of a second activity (druga djelatnost). -/
  pensSecond : Bp
  healthSecond : Bp
  /-- ZPD čl. 82 st. 6: paušal tax rate. -/
  pausalRate : Bp
  /-- Pravilnik čl. 5: share of the paušal tax paid in Vukovar, assisted areas
  (group I) and first-group islands. -/
  pausalAssisted : Bp
  /-- Pravilnik čl. 3 st. 1 t. 1–7: upper receipts bound and annual paušal base
  of each bracket. -/
  top1 : Cents
  base1 : Cents
  top2 : Cents
  base2 : Cents
  top3 : Cents
  base3 : Cents
  top4 : Cents
  base4 : Cents
  top5 : Cents
  base5 : Cents
  top6 : Cents
  base6 : Cents
  top7 : Cents
  base7 : Cents
  /-- ZPDV čl. 90 st. 1: small-business VAT exemption threshold. -/
  vatThreshold : Cents
  /-- ZPDV čl. 38 st. 1: standard VAT rate. -/
  vatRate : Bp
  /-- Zakon o porezu na dobit čl. 28: 10 % up to the revenue threshold, 18 % above. -/
  profitLow : Bp
  profitHigh : Bp
  profitThreshold : Cents
  /-- ZPD čl. 70 st. 19: final withholding tax on dividends. -/
  dividendRate : Bp
  deriving Repr

end HrTax.Model
