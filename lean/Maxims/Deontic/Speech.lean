/-
  42 Maxims, Part B: honesty vs kindness vs harm.

  Maxims: `tell-the-truth` ("Tell the truth, or at least don't lie"), `guard-your-tongue`
  ("Speak kindly, or keep silent") and `do-no-harm` ("First, do no harm").

  Someone is asked a question and picks one reply. A norm is a condition on the reply. We compare
  * the unconditioned readings ("always answer truthfully", "always speak kindly", "never cause
    any harm"), which contradict each other in hard cases, with
  * the wording on the site, whose escape clauses ("or at least don't lie", "or keep silent") make
    them consistent, and
  * an explicit priority rule for the remaining hard case.
  Which replies harm is a modelling choice, stated in `harms`.
-/
namespace Maxims.Deontic.Speech

/-- The possible replies. -/
inductive Reply
  | lie        -- say something false
  | hardTruth  -- say something true that hurts
  | kindTruth  -- say something true that does not hurt
  | silence    -- say nothing
  deriving DecidableEq, Repr

/-- A situation. -/
structure Situation where
  /-- Is there a true answer that does not hurt? -/
  kindTruthExists : Bool
  /-- Would staying silent let harm happen (for example, a warning is needed)? -/
  silenceHarms : Bool
  deriving DecidableEq, Repr

/-- Which replies are possible: a kind truth only if one exists. -/
def available (s : Situation) : Reply → Bool
  | .kindTruth => s.kindTruthExists
  | _ => true

/-- Modelling choice: a lie harms (it misleads), a hurtful truth harms (it hurts), a kind truth
does not, and silence harms only when the situation says so. -/
def harms (s : Situation) : Reply → Bool
  | .lie => true
  | .hardTruth => true
  | .kindTruth => false
  | .silence => s.silenceHarms

/-- A norm says which replies it allows in a situation. -/
abbrev Norm := Situation → Reply → Prop

/-- Some available reply satisfies every norm in the list. -/
def Satisfiable (s : Situation) (ns : List Norm) : Prop :=
  ∃ r, available s r = true ∧ ∀ n ∈ ns, n s r

/-! ### Unconditioned readings -/

/-- "Always answer, and answer truthfully." -/
def alwaysAnswerTruthfully : Norm := fun _ r => r = .hardTruth ∨ r = .kindTruth
/-- "Always speak kindly" (speak, and never hurtfully). -/
def alwaysSpeakKindly : Norm := fun _ r => r ≠ .hardTruth ∧ r ≠ .silence
/-- "Never cause any harm." -/
def neverHarm : Norm := fun s r => harms s r = false

/-! ### The site's wording -/

/-- `tell-the-truth`: "Tell the truth, or at least don't lie." -/
def dontLie : Norm := fun _ r => r ≠ .lie
/-- `guard-your-tongue`: "Speak kindly, or keep silent." -/
def kindOrSilent : Norm := fun _ r => r ≠ .hardTruth

/-- The hard case: the only true answer hurts; silence is harmless. -/
def hardQuestion : Situation := ⟨false, false⟩
/-- The warning case: the only true answer hurts, and silence would let harm happen. -/
def neededWarning : Situation := ⟨false, true⟩

/-- **Conflict: "always answer truthfully" and "always speak kindly" cannot both be met when the
only true answer hurts.** -/
theorem truthful_vs_kind_conflict : ¬ Satisfiable hardQuestion [alwaysAnswerTruthfully, alwaysSpeakKindly] := by
  rintro ⟨r, hr, h⟩
  have h1 := h alwaysAnswerTruthfully (by simp)
  have h2 := h alwaysSpeakKindly (by simp)
  cases r <;> simp_all [alwaysAnswerTruthfully, alwaysSpeakKindly, available, hardQuestion]

/-- **Conflict: "always answer truthfully" and "never cause harm" cannot both be met there
either.** -/
theorem truthful_vs_harmless_conflict : ¬ Satisfiable hardQuestion [alwaysAnswerTruthfully, neverHarm] := by
  rintro ⟨r, hr, h⟩
  have h1 := h alwaysAnswerTruthfully (by simp)
  have h2 := h neverHarm (by simp)
  cases r <;> simp_all [alwaysAnswerTruthfully, neverHarm, harms, available, hardQuestion]

/-- **Consistency: as worded on the site, the three maxims never conflict when silence is
harmless.** "Don't lie", "speak kindly or keep silent" and "do no harm" are all met by a kind
truth if there is one, and otherwise by silence. -/
theorem site_wording_consistent (s : Situation) (h : s.silenceHarms = false) :
    Satisfiable s [dontLie, kindOrSilent, neverHarm] := by
  refine ⟨.silence, rfl, ?_⟩
  intro n hn
  simp only [List.mem_cons, List.not_mem_nil, or_false] at hn
  rcases hn with rfl | rfl | rfl <;> simp [dontLie, kindOrSilent, neverHarm, harms, h]

/-- **Conflict that wording alone does not fix: when a warning is needed and the only true
warning hurts, every possible reply causes some harm**, so "do no harm" read as an absolute
cannot be met at all. -/
theorem do_no_harm_unsatisfiable_when_warning_needed : ¬ Satisfiable neededWarning [neverHarm] := by
  rintro ⟨r, hr, h⟩
  have := h neverHarm (by simp)
  cases r <;> simp_all [neverHarm, harms, available, neededWarning]

/-! ### A boundary condition for the remaining case (a choice, not a theorem about ethics) -/

/-- `do-no-harm` read as a duty not to let harm happen through silence: warn when needed. -/
def warnWhenNeeded : Norm := fun s r => s.silenceHarms = true → r ≠ .silence

/-- **Conflict: "don't lie", "speak kindly or keep silent" and "warn when needed" cannot all be
met when a warning is needed and the only true warning hurts.** -/
theorem warning_conflict : ¬ Satisfiable neededWarning [dontLie, kindOrSilent, warnWhenNeeded] := by
  rintro ⟨r, hr, h⟩
  have h1 := h dontLie (by simp)
  have h2 := h kindOrSilent (by simp)
  have h3 := h warnWhenNeeded (by simp)
  cases r <;> simp_all [dontLie, kindOrSilent, warnWhenNeeded, available, neededWarning]

/-- `guard-your-tongue` with an explicit boundary: speak kindly or keep silent, *unless* silence
would let harm happen. -/
def kindOrSilentUnlessWarning : Norm := fun s r => s.silenceHarms = false → r ≠ .hardTruth

/-- The norms with their priorities made explicit: never lie; warn when needed; otherwise speak
kindly or keep silent. -/
def prioritised : List Norm := [dontLie, warnWhenNeeded, kindOrSilentUnlessWarning]

/-- The reply the prioritised norms pick. -/
def choose (s : Situation) : Reply :=
  if s.kindTruthExists then .kindTruth else if s.silenceHarms then .hardTruth else .silence

/-- **Consistency: with the boundary condition, the norms can be met in every situation.** In the
warning case the chosen reply is the hard truth: honesty and the duty to warn outrank kindness. -/
theorem prioritised_consistent (s : Situation) : Satisfiable s prioritised := by
  refine ⟨choose s, ?_, ?_⟩
  · rcases s with ⟨k, w⟩; cases k <;> cases w <;> rfl
  · intro n hn
    simp only [prioritised, List.mem_cons, List.not_mem_nil, or_false] at hn
    rcases s with ⟨k, w⟩
    rcases hn with rfl | rfl | rfl <;> cases k <;> cases w <;>
      simp [choose, dontLie, warnWhenNeeded, kindOrSilentUnlessWarning]

/-- In the warning case the prioritised norms pick the hard truth. -/
theorem prioritised_warning : choose neededWarning = .hardTruth := rfl

end Maxims.Deontic.Speech
