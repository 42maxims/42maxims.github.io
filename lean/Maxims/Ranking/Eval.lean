/-
  42 Maxims: running the model in IEEE double precision on the real data.

  `lake exe scores ../data/maxims.json` parses the data file, runs the same generic definitions as
  Model.lean with `α := Float`, mirrors scoring.moral_rank's 200-step iteration and build.py's sort,
  and prints JSON (values and their exact 64-bit patterns). scripts/check_against_python.py
  compares that output with scoring.py.
-/
import Lean.Data.Json
import Maxims.Ranking.Model

namespace Maxims.Ranking.Eval
open Lean

def floatFns : Fns Float := ⟨Float.log, Float.sqrt, Nat.toFloat⟩

/-- Python 3.12+ `sum()` over floats (CPython `builtin_sum_impl`): Neumaier's compensated
summation, with the compensation added once at the end if it is non-zero and finite. -/
def neumaier (l : List Float) : Float := Id.run do
  let mut f : Float := 0.0
  let mut c : Float := 0.0
  for x in l do
    let t := f + x
    if f.abs >= x.abs then c := c + ((f - t) + x) else c := c + ((x - t) + f)
    f := t
  if c != 0.0 && c.isFinite then f := f + c
  return f

instance : PySum Float := ⟨neumaier⟩

def num (j : Json) : Except String Float := do
  let n ← j.getNum?
  -- mantissa / 10^exponent, both exact in a double here, so one correctly rounded division:
  -- the same double Python's float() gives for the decimal literal.
  pure (Float.ofInt n.mantissa / (10 ^ n.exponent).toFloat)

def parseVer : String → Except String Ver
  | "verified" => pure .verified
  | "probable" => pure .probable
  | "disputed" => pure .disputed
  | "unverified" => pure .unverified
  | "misattributed" => pure .misattributed
  | s => throw s!"unknown ver {s}"

def parseRel : String → Except String Rel
  | "expresses" => pure .expresses
  | "similar" => pure .similar
  | "partial" => pure .«partial»
  | "contrasts" => pure .contrasts
  | s => throw s!"unknown rel {s}"

def parseQuote (j : Json) : Except String (String × Quote Float) := do
  let concept ← j.getObjValAs? String "concept"
  let ver ← parseVer (← j.getObjValAs? String "ver")
  let rel ← parseRel (← j.getObjValAs? String "rel")
  let conf ← num (← j.getObjVal? "conf")
  let thinker ← j.getObjValAs? String "thinker"
  let tradition ← j.getObjValAs? String "tradition"
  let era ← j.getObjValAs? String "era"
  pure (concept, ⟨ver, rel, conf, thinker, tradition, era⟩)

/-- Direct `derives_from` parents of a tradition (none if it is not listed). -/
def parents (traditions : Json) (t : String) : List String :=
  match (traditions.getObjValD t).getObjValD "derives_from" |>.getArr? with
  | .ok arr => arr.toList.filterMap (fun x => x.getStr?.toOption)
  | .error _ => []

/-- Depth-first walk, like scoring.ancestors (terminates because it never revisits a node). -/
partial def ancGo (par : String → List String) : List String → List String → List String
  | [], seen => seen
  | a :: rest, seen => if a ∈ seen then ancGo par rest seen else ancGo par (par a ++ rest) (seen ++ [a])

def ancestors (par : String → List String) (t : String) : List String := ancGo par (par t) []

/-- The truthiness of a concept's `hold` field in Python. -/
def truthy : Json → Bool
  | .null => false
  | .bool b => b
  | .str s => s ≠ ""
  | .num n => n.mantissa ≠ 0
  | .arr a => a.size ≠ 0
  | .obj _ => true

structure Row where
  slug : String
  idx : Nat
  q : Float
  k : Float
  t : Float
  r : Nat
  e : Float
  traditions : Nat
  hold : Bool

/-- scoring.moral_rank(E, []) step for step, in the same floating-point order. -/
def moralRankPy (es : Array Float) (beta : Float := 0.2) (iters : Nat := 200) : Array Float := Id.run do
  let s := neumaier es.toList
  let tot := if s == 0 then 1.0 else s
  let e := es.map (· / tot)
  let mut r := e
  for _ in [0:iters] do
    let mut nxt := e.map ((1 - beta) * ·)
    for c in [0:e.size] do
      for d in [0:e.size] do
        nxt := nxt.set! d (nxt[d]! + beta * r[c]! * e[d]!)
    r := nxt
  let mx := r.foldl max 0
  let m := if mx == 0 then 1.0 else mx
  return r.map (fun x => 100 * x / m)

def bits (x : Float) : Json := Json.str (toString x.toBits.toNat)

def run (data : Json) : Except String Json := do
  let trJson ← data.getObjVal? "traditions"
  let concepts ← (← data.getObjVal? "concepts").getArr?
  let quoteArr ← (← data.getObjVal? "quotes").getArr?
  let quotes : List (String × Quote Float) ← quoteArr.toList.mapM parseQuote
  let par := parents trJson
  let anc := ancestors par
  let mut rows : Array Row := #[]
  for i in [0:concepts.size] do
    let c := concepts[i]!
    let slug ← c.getObjValAs? String "slug"
    let qs := (quotes.filter (·.1 == slug)).map (·.2)
    rows := rows.push ⟨slug, i, Q qs, K qs, T anc qs, R qs, evidence floatFns anc qs, traditions qs,
      truthy (c.getObjValD "hold")⟩
  let mr := moralRankPy (rows.map (·.e))
  let entries : List (Entry Float) := (rows.toList.zip mr.toList).map fun (row, m) =>
    ⟨row.slug, row.idx, m, row.t, row.k, row.traditions, row.hold⟩
  let order := entries.mergeSort (fun a b => !(before b a))
  let top := the42 order
  let out := (rows.toList.zip mr.toList).map fun (row, m) =>
    Json.mkObj [("slug", row.slug), ("Q", bits row.q), ("K", bits row.k), ("T", bits row.t),
      ("R", row.r), ("E", bits row.e), ("moral_rank", bits m), ("traditions", row.traditions),
      ("E_value", toString row.e), ("moral_rank_value", toString m)]
  pure <| Json.mkObj [("maxims", Json.arr out.toArray),
    ("order", Json.arr (order.map (fun x => Json.str x.slug)).toArray),
    ("the42", Json.arr (top.map (fun x => Json.str x.slug)).toArray)]

end Maxims.Ranking.Eval
