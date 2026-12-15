/-
  42 Maxims, Part B: a small deontic model of a few person-to-person maxims.

  Design rules (see lean/README.md):
  * No `axiom` anywhere. Every maxim is a *definition*: a property that a model may or may not
    have. Every theorem says "in any model where these norms and these assumptions hold, ...".
  * The golden rule does not prove honesty on its own. The derivations below only go through with
    an explicit *bridging assumption* (for example "no one wants to be deceived"), stated as a
    hypothesis, and `golden_rule_alone_entails_none` proves that without them nothing follows.
  * Consistency is shown by building an explicit, finite model.

  This models logical structure, not moral truth: it shows what follows from what, under which
  readings and assumptions. It does not show that any maxim is right.
-/
namespace Maxims.Deontic

/-- Kinds of act one person can do to another. -/
inductive Act
  | help | harm | deceive | backbite | breakPromise | retaliate
  deriving DecidableEq, Repr

/-- A model: the people, what each would or would not want done to them, and which acts are
forbidden or obligatory between them. Nothing is assumed about these fields. -/
structure Model where
  Agent : Type
  /-- `a` would not want `act` done to them. -/
  Unwanted : Agent → Act → Prop
  /-- `a` would want `act` done to them. -/
  Wanted : Agent → Act → Prop
  /-- `a` must not do `act` to `b`. -/
  Forbidden : Agent → Act → Agent → Prop
  /-- `a` ought to do `act` to `b`. -/
  Ought : Agent → Act → Agent → Prop

variable (M : Model)

/-! ### The golden rule (maxim `golden-rule`) in its two traditional forms -/

/-- Negative form (Confucius, Hillel): do not do to others what you would not want done to you. -/
def GoldenRuleNeg : Prop := ∀ a b act, M.Unwanted a act → M.Forbidden a act b

/-- Positive form (Matthew 7:12): do to others what you would want done to you. -/
def GoldenRulePos : Prop := ∀ a b act, M.Wanted a act → M.Ought a act b

/-- Basic deontic consistency ("axiom D", here only a definition): nothing is both obligatory
and forbidden. -/
def NoDilemmas : Prop := ∀ a b act, M.Ought a act b → ¬ M.Forbidden a act b

/-! ### Maxims, each read as a prohibition or duty between people -/

/-- `tell-the-truth` ("Tell the truth, or at least don't lie"), read as its floor: never deceive. -/
def TellTheTruth : Prop := ∀ a b, M.Forbidden a .deceive b

/-- `dont-backbite`: don't speak ill of people behind their backs. -/
def DontBackbite : Prop := ∀ a b, M.Forbidden a .backbite b

/-- `do-no-harm`: first, do no harm. -/
def DoNoHarm : Prop := ∀ a b, M.Forbidden a .harm b

/-- `keep-your-word`: keep your promises. -/
def KeepYourWord : Prop := ∀ a b, M.Forbidden a .breakPromise b

/-- `overcome-hatred-with-love` ("Meet hatred with love and evil with good"): towards anyone who
has wronged you, do not retaliate, and do good. `wronged b a` means `b` wronged `a`. -/
def OvercomeHatredWithLove (wronged : M.Agent → M.Agent → Prop) : Prop :=
  ∀ a b, wronged b a → M.Forbidden a .retaliate b ∧ M.Ought a .help b

/-! ### Bridging assumptions: claims about what people want, NOT consequences of the golden rule -/

/-- No one wants to be deceived. -/
def NoOneWantsDeceit : Prop := ∀ a, M.Unwanted a .deceive
/-- No one wants to be spoken ill of behind their back. -/
def NoOneWantsBackbiting : Prop := ∀ a, M.Unwanted a .backbite
/-- No one wants to be harmed. -/
def NoOneWantsHarm : Prop := ∀ a, M.Unwanted a .harm
/-- No one wants promises made to them broken. -/
def NoOneWantsBrokenPromises : Prop := ∀ a, M.Unwanted a .breakPromise
/-- No one wants to be retaliated against, even after doing wrong. -/
def NoOneWantsRetaliation : Prop := ∀ a, M.Unwanted a .retaliate
/-- Everyone wants to be helped, even after doing wrong. -/
def EveryoneWantsHelp : Prop := ∀ a, M.Wanted a .help

/-! ### Conditional derivations: golden rule + one bridging assumption ⟹ maxim -/

/-- **golden rule (negative) + "no one wants to be deceived" ⟹ tell-the-truth (don't lie).** -/
theorem tellTheTruth_of_goldenRule (hg : GoldenRuleNeg M) (hb : NoOneWantsDeceit M) :
    TellTheTruth M := fun a b => hg a b _ (hb a)

/-- **golden rule (negative) + "no one wants to be spoken ill of" ⟹ don't backbite.** -/
theorem dontBackbite_of_goldenRule (hg : GoldenRuleNeg M) (hb : NoOneWantsBackbiting M) :
    DontBackbite M := fun a b => hg a b _ (hb a)

/-- **golden rule (negative) + "no one wants to be harmed" ⟹ do no harm.** -/
theorem doNoHarm_of_goldenRule (hg : GoldenRuleNeg M) (hb : NoOneWantsHarm M) :
    DoNoHarm M := fun a b => hg a b _ (hb a)

/-- **golden rule (negative) + "no one wants promises to them broken" ⟹ keep your word.** -/
theorem keepYourWord_of_goldenRule (hg : GoldenRuleNeg M) (hb : NoOneWantsBrokenPromises M) :
    KeepYourWord M := fun a b => hg a b _ (hb a)

/-- **Both forms of the golden rule + "no one wants retaliation" + "everyone wants help" ⟹
overcome hatred with love, towards anyone at all who has wronged you.** The golden rule is
stated for every `b`, including people who did wrong; that universality does the work. -/
theorem overcomeHatredWithLove_of_goldenRule (hn : GoldenRuleNeg M) (hp : GoldenRulePos M)
    (hr : NoOneWantsRetaliation M) (hh : EveryoneWantsHelp M) (wronged : M.Agent → M.Agent → Prop) :
    OvercomeHatredWithLove M wronged :=
  fun a b _ => ⟨hn a b _ (hr a), hp a b _ (hh a)⟩

/-! ### What the golden rule does NOT give on its own -/

/-- A model in which nobody minds anything and nothing is forbidden or required. -/
def indifferent : Model := ⟨Unit, fun _ _ => False, fun _ _ => False, fun _ _ _ => False, fun _ _ _ => False⟩

/-- **The golden rule alone entails none of these maxims.** There is a model where both forms of
the golden rule hold (and there are no dilemmas) but lying, backbiting, harm and broken promises
are all allowed. So every derivation above really needs its bridging assumption. -/
theorem golden_rule_alone_entails_none :
    GoldenRuleNeg indifferent ∧ GoldenRulePos indifferent ∧ NoDilemmas indifferent ∧
      ¬ TellTheTruth indifferent ∧ ¬ DontBackbite indifferent ∧ ¬ DoNoHarm indifferent ∧
      ¬ KeepYourWord indifferent := by
  refine ⟨fun _ _ _ h => h, fun _ _ _ h => h, fun _ _ _ h => h.elim, ?_, ?_, ?_, ?_⟩ <;>
    exact fun h => h () ()

/-- **Mixed wishes break the golden rule.** If someone both wants and does not want the same act
done to them (say, blunt feedback), the two forms of the golden rule make it obligatory and
forbidden at once, which contradicts "no dilemmas". The rule needs settled wishes to apply. -/
theorem golden_rule_mixed_wishes_conflict (hn : GoldenRuleNeg M) (hp : GoldenRulePos M)
    (hd : NoDilemmas M) (a b : M.Agent) (act : Act) (hw : M.Wanted a act) (hu : M.Unwanted a act) :
    False :=
  hd a b act (hp a b act hw) (hn a b act hu)

/-! ### Consistency: all of it together has a model -/

/-- An explicit finite model: two people who both want help and want none of the other acts.
Forbidden = everything but help; obligatory = help. -/
def twoPeople : Model where
  Agent := Fin 2
  Unwanted := fun _ act => act ≠ .help
  Wanted := fun _ act => act = .help
  Forbidden := fun _ act _ => act ≠ .help
  Ought := fun _ act _ => act = .help

/-- **The golden rule (both forms), every bridging assumption above, no dilemmas and all five
derived maxims hold together in `twoPeople`: this set of norms is consistent.** -/
theorem deontic_model_consistent :
    GoldenRuleNeg twoPeople ∧ GoldenRulePos twoPeople ∧ NoDilemmas twoPeople ∧
      NoOneWantsDeceit twoPeople ∧ NoOneWantsBackbiting twoPeople ∧ NoOneWantsHarm twoPeople ∧
      NoOneWantsBrokenPromises twoPeople ∧ NoOneWantsRetaliation twoPeople ∧
      EveryoneWantsHelp twoPeople ∧
      TellTheTruth twoPeople ∧ DontBackbite twoPeople ∧ DoNoHarm twoPeople ∧
      KeepYourWord twoPeople ∧ (∀ w, OvercomeHatredWithLove twoPeople w) := by
  refine ⟨fun _ _ _ h => h, fun _ _ _ h => h, ?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_, ?_⟩
  · intro _ _ act h1 h2; exact h2 h1
  all_goals simp [twoPeople, NoOneWantsDeceit, NoOneWantsBackbiting, NoOneWantsHarm,
    NoOneWantsBrokenPromises, NoOneWantsRetaliation, EveryoneWantsHelp, TellTheTruth, DontBackbite,
    DoNoHarm, KeepYourWord, OvercomeHatredWithLove]

end Maxims.Deontic
