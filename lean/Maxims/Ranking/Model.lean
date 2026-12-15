/-
  42 Maxims: the Moral Rank model.

  This file is a line-by-line port of the scoring in scoring.py and of the ordering and
  "The 42" selection in build.py. Every definition is generic in the number type `α`, so the
  same code is used twice:
  * with `α := ℝ` (exact real arithmetic), where the theorems in Maxims/Ranking/Theorems.lean
    are proved, and
  * with `α := Float` (IEEE doubles, like Python), which `lake exe scores` runs on the real
    data/maxims.json so scripts/check_against_python.py can compare it with scoring.py.

  Python sums with a left fold in list order and visits dictionary keys in first-insertion
  order; the definitions below do the same (`fsum` is a left fold, `uniq` keeps the first
  occurrence), so the Float run reproduces Python's rounding, not just its maths.
-/
import Mathlib.Analysis.SpecialFunctions.Log.Basic
import Mathlib.Analysis.SpecialFunctions.Sqrt

namespace Maxims.Ranking

/-- Verification label of a quote (scoring.py `VER`). -/
inductive Ver
  | verified | probable | disputed | unverified | misattributed
  deriving DecidableEq, Repr

/-- How closely a quote expresses its maxim (scoring.py `REL`). -/
inductive Rel
  | expresses | similar | «partial» | contrasts
  deriving DecidableEq, Repr

/-- One quote, with only the fields scoring.py reads. -/
structure Quote (α : Type) where
  ver : Ver
  rel : Rel
  conf : α
  thinker : String
  tradition : String
  era : String

section Generic

variable {α : Type} [Add α] [Mul α] [Div α] [Max α] [OfScientific α] [OfNat α 0]
  [LT α] [LE α] [DecidableRel (α := α) (· < ·)] [DecidableRel (α := α) (· ≤ ·)]

/-- `VER` in scoring.py. -/
def verW : Ver → α
  | .verified => 1.0
  | .probable => 0.6
  | .disputed => 0.2
  | .unverified => 0.0
  | .misattributed => 0.0

/-- `REL` in scoring.py. -/
def relW : Rel → α
  | .expresses => 1.0
  | .similar => 0.7
  | .«partial» => 0.4
  | .contrasts => 0.0

/-- Quote weight `w = VER[ver] × REL[rel] × conf`. -/
def weight (q : Quote α) : α := verW q.ver * relW q.rel * q.conf

/-- How Python's `sum(...)` adds up a list of numbers. Over ℝ this is the exact sum (a left fold).
For Float it is the compensated (Neumaier) summation that Python 3.12+ uses for floats, see
`Maxims.Ranking.Eval`; in exact arithmetic the two are the same sum. -/
class PySum (α : Type) where
  pysum : List α → α

variable [PySum α]

/-- Python's `sum(...)`. -/
def fsum (l : List α) : α := PySum.pysum l

/-- Distinct keys in first-appearance order (the key order of a Python dict). -/
def uniq (l : List String) : List String :=
  l.foldl (fun acc x => if x ∈ acc then acc else acc ++ [x]) []

/-- `best_k` / `best_t` in scoring.py: the strongest weight among the quotes whose `key` is `k`,
starting from 0. -/
def best (key : Quote α → String) (l : List (Quote α)) (k : String) : α :=
  (l.filter (fun q => key q = k)).foldl (fun m q => max m (weight q)) 0

/-- `Q = Σ w`. -/
def Q (l : List (Quote α)) : α := fsum (l.map weight)

/-- `K = Σ` over thinkers of that thinker's strongest weight. -/
def K (l : List (Quote α)) : α :=
  fsum ((uniq (l.map Quote.thinker)).map (best Quote.thinker l))

/-- A tradition "supports" the maxim when its strongest quote has positive weight. -/
def supports (l : List (Quote α)) (t : String) : Bool := decide (0 < best Quote.tradition l t)

/-- Tradition `t` is discounted when one of its ancestors (`anc t`, the transitive
`derives_from` closure) also supports the maxim. -/
def discounted (anc : String → List String) (l : List (Quote α)) (t : String) : Bool :=
  (anc t).any (supports l)

/-- `indep(t)`: 0.5 if discounted, else 1.0. -/
def indep (anc : String → List String) (l : List (Quote α)) (t : String) : α :=
  if discounted anc l t then 0.5 else 1.0

/-- `T = Σ` over traditions of `indep(t) ×` that tradition's strongest weight. -/
def T (anc : String → List String) (l : List (Quote α)) : α :=
  fsum ((uniq (l.map Quote.tradition)).map (fun t => indep anc l t * best Quote.tradition l t))

/-- `R`: the number of periods with at least one quote of weight ≥ 0.3. -/
def R (l : List (Quote α)) : Nat :=
  (uniq ((l.filter (fun q => (0.3 : α) ≤ weight q)).map Quote.era)).length

/-- Number of supporting traditions (`breakdown["traditions"]`). -/
def traditions (l : List (Quote α)) : Nat :=
  ((uniq (l.map Quote.tradition)).filter (supports l)).length

/-- The non-field functions E needs, supplied per number type. -/
structure Fns (α : Type) where
  log : α → α
  sqrt : α → α
  ofNat : Nat → α

/-- `E = ln(1+Q) + √K + 3·T + 1.5·R` (the weights `W_Q = W_K = 1.0` are left out: `1.0 * x = x`
exactly, also in floating point). -/
def evidence (F : Fns α) (anc : String → List String) (l : List (Quote α)) : α :=
  F.log (1.0 + Q l) + F.sqrt (K l) + 3.0 * T anc l + 1.5 * F.ofNat (R l)

/-- The Moral Rank scale with no concept links: `100 × E / max E`, with Python's `or 1.0` guard
when the maximum is 0. -/
def moralRank (maxE e : α) : α :=
  100.0 * e / (if maxE ≤ 0.0 ∧ 0.0 ≤ maxE then 1.0 else maxE)

/-- `max(E.values())` (all E are ≥ 0, so starting the fold at 0 changes nothing). -/
def maxOf (l : List α) : α := l.foldl max 0

/-- One maxim as the ranking sees it. `idx` is its position in data/maxims.json. -/
structure Entry (α : Type) where
  slug : String
  idx : Nat
  mr : α
  t : α
  k : α
  traditions : Nat
  hold : Bool

/-- `a` is ranked before `b`. build.py sorts by the key `(-MR, -T, -K)` with Python's stable
sort, so any remaining tie keeps data-file order: that is the last comparison here. -/
def before (a b : Entry α) : Bool :=
  if b.mr < a.mr then true else if a.mr < b.mr then false else
  if b.t < a.t then true else if a.t < b.t then false else
  if b.k < a.k then true else if a.k < b.k then false else
  decide (a.idx < b.idx)

/-- build.py: `traditions >= 2 and not hold`. -/
def qualifies (e : Entry α) : Bool := decide (2 ≤ e.traditions) && !e.hold

/-- build.py: `qualifying[:42]`, where `order` is the ranked list. -/
def the42 (order : List (Entry α)) : List (Entry α) := (order.filter qualifies).take 42

end Generic

/-- Over ℝ, Python's `sum` is just the sum (a left fold from 0). -/
noncomputable instance : PySum ℝ := ⟨fun l => l.foldl (· + ·) 0⟩

/-- Real-number functions for the proofs. -/
noncomputable def realFns : Fns ℝ := ⟨Real.log, Real.sqrt, fun n => (n : ℝ)⟩

end Maxims.Ranking
