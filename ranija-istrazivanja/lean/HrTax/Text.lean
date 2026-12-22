import Lean

/-!
# Statute text as data

Consolidated versions of Croatian acts are stored as lists of articles, each a
list of paragraph strings exactly as produced by `ingest/consolidate.py` from
the Narodne novine (NN) HTML, as `Text` (a list of characters written with
`txt! "…"`, which elaborates the literal to an explicit `List Char`, so the
kernel never has to decode UTF-8 byte arrays).  Amending instructions are stored with their
quoted payload.  All predicates here are computable `Bool` functions, so every
fault certificate in `HrTax.Faults` is closed by `decide +kernel`: the kernel
itself evaluates the claim on the extracted text, using no axiom beyond `propext`.
-/

namespace HrTax

/-- Statute text: characters in order. -/
abbrev Text := List Char

open Lean Elab Term in
/-- `txt! "…"` is the string literal as an explicit `List Char`. -/
elab "txt!" s:str : term => return toExpr s.getString.toList

/-- `needle` occurs as a contiguous sublist of `hay`. -/
def isInfixB : List Char → List Char → Bool
  | [], _ => true
  | _, [] => false
  | n, h@(_ :: t) => n.isPrefixOf h || isInfixB n t

/-- Substring test on statute text. -/
def contains (hay needle : Text) : Bool := isInfixB needle hay

/-- Number of occurrences of a character. -/
def countC (c : Char) (s : Text) : Nat := s.count c

/-- `p` begins with `pre`. -/
def startsWith (p pre : Text) : Bool := pre.isPrefixOf p

/-- The label `n` of a paragraph printed as `(n) …`, if it has one. -/
def label (p : Text) : Option Text :=
  match p with
  | '(' :: rest =>
      let ds := rest.takeWhile (fun c => c != ')')
      if 0 < ds.length && ds.length ≤ 4 && (rest.drop ds.length).head? == some ')' then
        some ds
      else none
  | _ => none

/-- One article (članak) of an act: its number and paragraphs in order. -/
structure Article where
  num : String
  paras : List Text

/-- The article survives only as the placeholder "Brisan." (deleted). -/
def Article.deleted (a : Article) : Bool := a.paras == [txt! "Brisan."]

/-- Labels of the article's stavci, in order. -/
def Article.stavci (a : Article) : List Text := a.paras.filterMap label

/-- The article has a paragraph labelled `(n)`. -/
def Article.hasStavak (a : Article) (n : Text) : Bool := a.stavci.contains n

/-- Paragraphs of stavak `n`: the one labelled `(n)` and the unlabelled ones
(points, tails) that follow it up to the next labelled paragraph. -/
def Article.stavak (a : Article) (n : Text) : List Text :=
  match a.paras.dropWhile (fun p => label p != some n) with
  | [] => []
  | p :: ps => p :: ps.takeWhile (fun q => (label q).isNone)

/-- Some paragraph in the list contains `needle`. -/
def anyContains (ps : List Text) (needle : Text) : Bool := ps.any (contains · needle)

/-- Total count of a character over a list of paragraphs. -/
def countAll (c : Char) (ps : List Text) : Nat := (ps.map (countC c)).sum

/-- An amending instruction: the sentence and the quoted text it inserts. -/
structure Instruction where
  /-- NN ELI of the amending act. -/
  nn : String
  /-- Article of the amending act. -/
  art : String
  text : Text
  payload : List Text := []

/-- Some paragraph of `ps` is a point (točka) labelled `n`: `n. …` or `n) …`. -/
def hasPoint (ps : List Text) (n : Text) : Bool :=
  ps.any (fun p => startsWith p (n ++ txt! ". ") || startsWith p (n ++ txt! ") "))

/-- The list has a repeated element. -/
def hasDup : List Text → Bool
  | [] => false
  | x :: xs => xs.contains x || hasDup xs

/-- Every paragraph of `ps` lacks `needle`. -/
def noneContains (ps : List Text) (needle : Text) : Bool := !anyContains ps needle

end HrTax
