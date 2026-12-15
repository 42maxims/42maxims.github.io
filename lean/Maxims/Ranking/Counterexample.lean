/-
  42 Maxims: the `derives_from` discount means adding a quote CAN lower a maxim's score.

  This is why `evidence_mono` (Theorems.lean) needs its "no new discount" condition: the plain
  claim "adding a quote never lowers E" is false, and this file proves it is false.
-/
import Maxims.Ranking.Theorems

namespace Maxims.Ranking

/-- A verified Stoic quote that fully expresses a maxim. -/
noncomputable def stoicQuote : Quote ℝ :=
  ⟨.verified, .expresses, 1, "a Stoic", "stoicism", "classical"⟩

/-- A weak, verified, partial quote from Greek philosophy (weight 0.4 × 1/4 = 0.1). -/
noncomputable def greekQuote : Quote ℝ :=
  ⟨.verified, .«partial», 1 / 4, "a Greek philosopher", "greek-philosophy", "classical"⟩

/-- As in data/maxims.json: Stoicism derives from Greek philosophy. -/
def toyAncestors (t : String) : List String :=
  if t = "stoicism" then ["greek-philosophy"] else []

theorem toy_before :
    Q [stoicQuote] = 1 ∧ K [stoicQuote] = 1 ∧ T toyAncestors [stoicQuote] = 1 ∧ R [stoicQuote] = 1 := by
  refine ⟨?_, ?_, ?_, ?_⟩ <;>
    norm_num [Q, K, T, R, fsum, PySum.pysum, uniq, best, weight, verW, relW, indep, discounted, supports,
      toyAncestors, stoicQuote]

theorem toy_after :
    Q [stoicQuote, greekQuote] = 11 / 10 ∧ K [stoicQuote, greekQuote] = 11 / 10 ∧
      T toyAncestors [stoicQuote, greekQuote] = 3 / 5 ∧ R [stoicQuote, greekQuote] = 1 := by
  refine ⟨?_, ?_, ?_, ?_⟩ <;>
    norm_num [Q, K, T, R, fsum, PySum.pysum, uniq, best, weight, verW, relW, indep, discounted, supports,
      toyAncestors, stoicQuote, greekQuote]

/-- **Counterexample.** Adding a verified quote with positive weight lowers E: the Greek quote
makes Greek philosophy a supporting tradition, which halves Stoicism's weight in T
(1 → 0.5 + 0.1), and the small gains in Q and K do not make up for it. -/
theorem adding_quote_can_lower_evidence :
    0 < weight greekQuote ∧
      evidence realFns toyAncestors [stoicQuote, greekQuote] <
        evidence realFns toyAncestors [stoicQuote] := by
  refine ⟨by norm_num [weight, verW, relW, greekQuote], ?_⟩
  obtain ⟨b1, b2, b3, b4⟩ := toy_before
  obtain ⟨a1, a2, a3, a4⟩ := toy_after
  unfold evidence realFns
  simp only [b1, b2, b3, b4, a1, a2, a3, a4]
  -- ln 2.1 - ln 2 = ln 1.05 ≤ 0.05, and √1.1 < 2
  have hlog : Real.log (21 / 10) ≤ Real.log 2 + 1 / 20 := by
    have h := Real.log_le_sub_one_of_pos (show (0 : ℝ) < 21 / 20 by norm_num)
    have hm : Real.log (21 / 10) = Real.log 2 + Real.log (21 / 20) := by
      rw [← Real.log_mul (by norm_num) (by norm_num)]; norm_num
    linarith
  have hsqrt : Real.sqrt (11 / 10) < 2 := by
    rw [Real.sqrt_lt' (by norm_num)]; norm_num
  norm_num at hsqrt ⊢
  linarith

/-- So "adding a quote never lowers a maxim's score" is false as a general statement. -/
theorem not_evidence_always_mono :
    ¬ ∀ (anc : String → List String) (l : List (Quote ℝ)) (q : Quote ℝ),
        ConfOK (l ++ [q]) → evidence realFns anc l ≤ evidence realFns anc (l ++ [q]) := by
  intro h
  have hc : ConfOK ([stoicQuote] ++ [greekQuote]) := by
    intro x hx
    simp only [List.singleton_append, List.mem_cons, List.not_mem_nil,
      or_false] at hx
    rcases hx with rfl | rfl <;> norm_num [stoicQuote, greekQuote]
  have := h toyAncestors [stoicQuote] greekQuote hc
  have := adding_quote_can_lower_evidence.2
  simp only [List.singleton_append] at *
  linarith

end Maxims.Ranking
