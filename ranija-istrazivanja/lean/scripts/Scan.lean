import HrTax

/-!
# Exhaustive scans of the household model

Run: `lake env lean --run scripts/Scan.lean <outdir>`

1. `mono.json` — for each year, rate setting and pension-pillar choice, the
   employee's monthly net wage is evaluated at every cent from 0 to 3.000,00 €
   and every 10 cents up to 15.000,00 €: any decrease is recorded (one-cent
   dips are rounding of the separately rounded contribution and tax), and the
   effective marginal rate (EMTR) is measured over 1 € steps.
2. `cliffs.json` — the loss of household disposable income when one dependant's
   annual receipts cross the ZPD čl. 17 st. 1 ceiling by one cent, for 1–5
   children, a dependent spouse, several wages and rate settings; and the
   width of the "dead zone": how much more the dependant must earn before the
   household is back where it was at the ceiling.
-/

open HrTax.Model

structure Cfg where
  name : String
  p : Params
  lo : Bp
  hi : Bp

def cfgs : List Cfg := [
  ⟨"2024 default 20/30", y2024, 2000, 3000⟩, ⟨"2024 minimum 15/25", y2024, 1500, 2500⟩,
  ⟨"2024 Zagreb maximum 23,6/35,4", y2024, 2360, 3540⟩,
  ⟨"2025 default 20/30", y2025, 2000, 3000⟩, ⟨"2025 minimum 15/25", y2025, 1500, 2500⟩,
  ⟨"2025 Zagreb maximum 23/33", y2025, 2300, 3300⟩]

def net (c : Cfg) (pil : Bool) (g : Int) : Int :=
  g - c.p.contrib pil g - c.p.advance c.lo c.hi pil 0 0 g

def jstr (s : String) : String := "\"" ++ s ++ "\""

def scanMono (c : Cfg) (pil : Bool) : String := Id.run do
  let mut prev := net c pil 0
  let mut prevG : Int := 0
  let mut dips : Nat := 0
  let mut worst : Int := 0
  let mut worstAt : Int := 0
  let mut bigDips : List Int := []
  -- cent steps up to 3.000,00 €, then 10-cent steps up to 15.000,00 €
  let mut gs : Array Int := #[]
  for i in [1:300001] do gs := gs.push i
  for i in [30001:150001] do gs := gs.push (10 * i)
  for g in gs do
    let n := net c pil g
    let d := n - prev
    if d < 0 then
      dips := dips + 1
      if d < worst then
        worst := d
        worstAt := prevG
      if d < -1 then bigDips := g :: bigDips
    prev := n
    prevG := g
  -- EMTR over 1 € steps
  let mut maxE : Int := 0
  let mut maxEAt : Int := 0
  let mut bands : List String := []
  for e in [1:15000] do
    let g := (e : Int) * 100
    let em := 10000 - (net c pil (g + 100) - net c pil g) * 100  -- basis points
    if em > maxE then
      maxE := em
      maxEAt := g
    if e ∈ [300, 500, 700, 701, 1000, 1299, 1300, 2000, 3000, 5000, 6000, 8000, 12000] then
      bands := s!"{jstr (toString e)}: {em}" :: bands
  return "{" ++ s!"\"config\": {jstr c.name}, \"pillar2\": {pil}, \"dips\": {dips}, \"worst_dip_cents\": {worst}, " ++
    s!"\"worst_dip_at\": {worstAt}, \"dips_over_1c\": {bigDips.length}, \"max_emtr_bp\": {maxE}, " ++
    s!"\"max_emtr_at_eur\": {maxEAt / 100}, \"emtr_bp_at_eur\": " ++ "{" ++ ", ".intercalate bands.reverse ++ "}}"

def household (c : Cfg) (g : Int) (spouse : Option Int) (kids : List Int) : Household :=
  { gross := g, rates := some (c.lo, c.hi), spouse := spouse, children := kids }

/-- Loss when the first dependant's receipts go from the ceiling to one cent over,
net of that extra cent; equals the dead-zone width. -/
def cliff (c : Cfg) (g : Int) (spouse : Bool) (n : Nat) : Int :=
  let L := c.p.depLimit
  let rest := List.replicate (n - 1) 0
  let (h0, h1) :=
    if spouse then (household c g (some L) (List.replicate n 0), household c g (some (L + 1)) (List.replicate n 0))
    else (household c g none (L :: rest), household c g none ((L + 1) :: rest))
  h0.disposable c.p - h1.disposable c.p + 1

def scanCliffs : List String := Id.run do
  let mut out := []
  for c in cfgs do
    for g in [100000, 150000, 200000, 300000, 500000, 800000] do
      for n in [1, 2, 3, 4, 5] do
        out := ("{" ++ s!"\"config\": {jstr c.name}, \"gross_eur\": {g / 100}, \"dependant\": \"child\", " ++
          s!"\"children\": {n}, \"limit\": {c.p.depLimit}, \"cliff_cents\": {cliff c g false n}" ++ "}") :: out
      out := ("{" ++ s!"\"config\": {jstr c.name}, \"gross_eur\": {g / 100}, \"dependant\": \"spouse\", " ++
        s!"\"children\": 0, \"limit\": {c.p.depLimit}, \"cliff_cents\": {cliff c g true 0}" ++ "}") :: out
  return out.reverse

def main (args : List String) : IO Unit := do
  let dir := args.headD "."
  let cl := scanCliffs
  IO.FS.writeFile (dir ++ "/cliffs.json") ("[\n" ++ ",\n".intercalate cl ++ "\n]\n")
  IO.println s!"cliffs: {cl.length} rows"
  let mut rows := []
  for c in cfgs do
    for pil in [true, false] do
      let r := scanMono c pil
      IO.println r
      rows := r :: rows
  IO.FS.writeFile (dir ++ "/mono.json") ("[\n" ++ ",\n".intercalate rows.reverse ++ "\n]\n")
