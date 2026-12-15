/-
  42 Maxims, Part B: mercy vs justice.

  Maxims: `forgiveness` ("Forgive, and keep forgiving"), `defend-the-vulnerable` ("Defend the
  widow, the orphan and the poor") and `justice` ("Do what is just, even when it costs you").

  Someone has wronged a person, and we choose a response. Read without conditions, "forgive"
  (let the whole matter go) and "do what is just" (see the wrong put right) contradict each other.
  Separating the personal response (revenge, grudges) from redress (restitution and protection)
  makes them consistent. That separation is a modelling choice; this file shows it is enough.
-/
namespace Maxims.Deontic.Justice

/-- A response to a wrong, as four yes/no choices. -/
structure Response where
  /-- pay the wrongdoer back with harm -/
  retaliate : Bool
  /-- keep holding the wrong against them -/
  holdGrudge : Bool
  /-- require the wrong to be put right (restitution, redress) -/
  requireRedress : Bool
  /-- stand with the person who was wronged -/
  protectVictim : Bool
  deriving DecidableEq, Repr

/-- The case: was the person wronged vulnerable (a widow, an orphan, someone poor)? -/
structure Case where
  victimVulnerable : Bool
  deriving DecidableEq, Repr

/-- A norm says which responses it allows in a case. -/
abbrev Norm := Case → Response → Prop

/-- Some response satisfies every norm in the list. -/
def Satisfiable (c : Case) (ns : List Norm) : Prop := ∃ r, ∀ n ∈ ns, n c r

/-! ### Unconditioned readings -/

/-- "Forgive" read as letting the whole matter go: no revenge, no grudge, and no claim to redress. -/
def forgiveEverything : Norm := fun _ r => r.retaliate = false ∧ r.holdGrudge = false ∧ r.requireRedress = false
/-- "Do what is just" read as: every wrong must be put right. -/
def justiceRequiresRedress : Norm := fun _ r => r.requireRedress = true
/-- "Defend the widow, the orphan and the poor": when the victim is vulnerable, stand with them
and see the wrong put right. -/
def defendVulnerable : Norm := fun c r =>
  c.victimVulnerable = true → r.protectVictim = true ∧ r.requireRedress = true

/-- **Conflict: unconditioned forgiveness and unconditioned justice contradict each other in
every case.** -/
theorem forgive_vs_justice_conflict (c : Case) :
    ¬ Satisfiable c [forgiveEverything, justiceRequiresRedress] := by
  rintro ⟨r, h⟩
  have h1 := h forgiveEverything (by simp)
  have h2 := h justiceRequiresRedress (by simp)
  simp_all [forgiveEverything, justiceRequiresRedress]

/-- **Conflict: unconditioned forgiveness and defending the vulnerable contradict each other
whenever the person wronged is vulnerable.** -/
theorem forgive_vs_defend_conflict :
    ¬ Satisfiable ⟨true⟩ [forgiveEverything, defendVulnerable] := by
  rintro ⟨r, h⟩
  have h1 := h forgiveEverything (by simp)
  have h2 := h defendVulnerable (by simp)
  simp_all [forgiveEverything, defendVulnerable]

/-! ### With the boundary made explicit -/

/-- `forgiveness` as a personal stance: no revenge and no grudge. It says nothing about redress. -/
def forgivePersonally : Norm := fun _ r => r.retaliate = false ∧ r.holdGrudge = false

/-- The response that forgives personally and still sees justice done. -/
def mercifulAndJust : Response := ⟨false, false, true, true⟩

/-- **Consistency: forgiving personally, doing what is just and defending the vulnerable can be
met together in every case**, by giving up revenge and grudges while still requiring redress
and standing with the person who was wronged. -/
theorem mercy_and_justice_consistent (c : Case) :
    Satisfiable c [forgivePersonally, justiceRequiresRedress, defendVulnerable] := by
  refine ⟨mercifulAndJust, ?_⟩
  intro n hn
  simp only [List.mem_cons, List.not_mem_nil, or_false] at hn
  rcases hn with rfl | rfl | rfl <;>
    simp [forgivePersonally, justiceRequiresRedress, defendVulnerable, mercifulAndJust]

/-- **The boundary is exactly the redress clause:** any response that satisfies personal
forgiveness and justice also satisfies "forgive everything" except for redress, so it is the
claim to redress, and nothing else, that separates the two readings of forgiveness. -/
theorem boundary_is_redress (c : Case) (r : Response) (hf : forgivePersonally c r)
    (hj : justiceRequiresRedress c r) :
    ¬ forgiveEverything c r ∧ forgiveEverything c { r with requireRedress := false } := by
  simp_all [forgivePersonally, justiceRequiresRedress, forgiveEverything]

end Maxims.Deontic.Justice
