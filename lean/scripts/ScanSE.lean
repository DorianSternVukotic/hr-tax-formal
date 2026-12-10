import HrTax

/-!
# Scan of the self-employment regimes

Run: `lake env lean --run scripts/ScanSE.lean <outdir>` → `<outdir>/regimes.json`

* `curves` — take-home per regime for client spend 5.000 … 200.000 € (1.000 € steps),
  zero expenses, for 2025/2026 and default / Zagreb-maximum rates; the employee
  column stops where the wage would pass the maximum contribution basis (not modelled).
* `vat_cliff` — loss at 60.000,00 → 60.000,01 € of steady receipts and the end of the
  dead zone, B2B and B2C.
* `doo_vs_obrt` — client spends at which d.o.o. and obrt on books swap places.
* `profit_cliff` — loss at 1.000.000,00 → 1.000.000,01 € of revenue and dead-zone end, for
  profit margins of 5–40 % (expenses proportional to revenue).
* `pausal_steps` — tax jump at every bracket bound.
-/

open HrTax.Model

structure Cfg where
  name : String
  p : Params
  s : SEParams
  lo : Bp
  hi : Bp

def cfgs : List Cfg := [
  ⟨"2025 default 20/30", y2025, se2025, 2000, 3000⟩, ⟨"2025 Zagreb 23/33", y2025, se2025, 2300, 3300⟩,
  ⟨"2026 default 20/30", y2025, se2026, 2000, 3000⟩, ⟨"2026 Zagreb 23/33", y2025, se2026, 2300, 3300⟩]

def jstr (s : String) : String := "\"" ++ s ++ "\""
def jopt : Option Int → String
  | some v => toString v
  | none => "null"

/-- Smallest `r` in `(lo, hi]` with `target ≤ f r`, for monotone `f`. -/
def firstReach (f : Int → Int) (target lo hi : Int) : Option Int := Id.run do
  if f hi < target then return none
  let mut a := lo
  let mut b := hi
  for _ in [0:80] do
    if b - a ≤ 1 then break
    let m := (a + b) / 2
    if target ≤ f m then b := m else a := m
  return some b

def employeeOk (c : Cfg) (r : Int) : Bool :=
  r * 10000 / (12 * (10000 + c.p.health)) ≤ c.s.basis c.s.kMax

def row (c : Cfg) (r : Int) : String :=
  let emp := if employeeOk c r then some (c.p.employeeNet c.lo c.hi r) else none
  let vals : List (String × Option Int) := [
    ("employee", emp), ("pausal", c.s.pausalNet c.p r 0), ("obrt", some (c.s.obrtNet c.p c.lo c.hi r 0)),
    ("doo", some (c.s.dooNet c.p c.lo c.hi r 0)), ("side_pausal", c.s.sideNet false r 0),
    ("pensioner_pausal", c.s.sideNet true r 0)]
  let best := (vals.take 4).foldl (fun (acc : String × Int) (kv : String × Option Int) =>
    match kv.2 with
    | some v => if v > acc.2 then (kv.1, v) else acc
    | none => acc) ("", -1)
  "{\"r\": " ++ toString r ++ String.join (vals.map fun (k, v) => ", " ++ jstr k ++ ": " ++ jopt v) ++
    ", \"best_standalone\": " ++ jstr best.1 ++ "}"

def curves (c : Cfg) : String :=
  let rs := (List.range 196).map fun (i : Nat) => (5000 + 1000 * (i : Int)) * 100
  "{\"cfg\": " ++ jstr c.name ++ ", \"rows\": [\n    " ++ ",\n    ".intercalate (rs.map (row c)) ++ "]}"

def vatCliff (c : Cfg) (b2c : Bool) : String :=
  let f := c.s.soleTrader c.p c.lo c.hi b2c
  let t := c.s.vatThreshold
  let v0 := f t
  let end_ := firstReach f v0 t (3 * t)
  "{\"cfg\": " ++ jstr c.name ++ ", \"b2c\": " ++ toString b2c ++ ", \"at_threshold\": " ++ toString v0 ++
    ", \"one_cent_above\": " ++ toString (f (t + 1)) ++ ", \"loss\": " ++ toString (v0 - f (t + 1)) ++
    ", \"dead_zone_end\": " ++ jopt end_ ++ "}"

def dooVsObrt (c : Cfg) : String :=
  let d := fun r => c.s.dooNet c.p c.lo c.hi r 0 - c.s.obrtNet c.p c.lo c.hi r 0
  -- scan in 10 € steps from 5.000 to 500.000 €: where does the sign of (d.o.o. − obrt) change?
  let rs := (List.range 49500).map fun (i : Nat) => 500000 + 1000 * (i : Int)
  let sw := (rs.zip (rs.drop 1)).filterMap fun (a, b) => if (d a > 0) != (d b > 0) then some b else none
  "{\"cfg\": " ++ jstr c.name ++ ", \"doo_minus_obrt_sign_changes_at\": " ++ toString sw ++ "}"

def profitCliff (c : Cfg) (marginBp : Int) : String :=
  let T := c.s.profitThreshold
  let f := fun rev => c.s.dooNet c.p c.lo c.hi rev (rev - pct rev marginBp)
  let v0 := f T
  "{\"cfg\": " ++ jstr c.name ++ ", \"margin_bp\": " ++ toString marginBp ++ ", \"at_threshold\": " ++ toString v0 ++
    ", \"loss\": " ++ toString (v0 - f (T + 1)) ++ ", \"dead_zone_end\": " ++ jopt (firstReach f v0 T (3 * T)) ++ "}"

def steps (c : Cfg) : String :=
  let ts := [c.s.top1, c.s.top2, c.s.top3, c.s.top4, c.s.top5, c.s.top6]
  let one := fun t => c.s.pausalTax false ((c.s.pausalBase (t + 1)).getD 0) - c.s.pausalTax false ((c.s.pausalBase t).getD 0)
  "{\"cfg\": " ++ jstr c.name ++ ", \"bounds\": " ++ toString ts ++ ", \"tax_jump\": " ++ toString (ts.map one) ++ "}"

def main (args : List String) : IO Unit := do
  let out := args.headD "."
  let j := "{\n\"curves\": [\n  " ++ ",\n  ".intercalate (cfgs.map curves) ++
    "],\n\"vat_cliff\": [\n  " ++ ",\n  ".intercalate (cfgs.flatMap fun c => [vatCliff c false, vatCliff c true]) ++
    "],\n\"doo_vs_obrt\": [\n  " ++ ",\n  ".intercalate (cfgs.map dooVsObrt) ++
    "],\n\"profit_cliff\": [\n  " ++ ",\n  ".intercalate (cfgs.flatMap fun c => [500, 1000, 2000, 3000, 4000].map (profitCliff c)) ++
    "],\n\"pausal_steps\": [\n  " ++ ",\n  ".intercalate ((cfgs.take 1).map steps) ++ "]\n}\n"
  IO.FS.writeFile (out ++ "/regimes.json") j
  IO.println s!"wrote {out}/regimes.json"
