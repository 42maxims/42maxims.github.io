/-
  42 Maxims: theorems about the Moral Rank model (Maxims/Ranking/Model.lean), over the reals.

  Plain-English summaries of every theorem are in lean/README.md and on the site at /formal/.
-/
import Maxims.Ranking.Model

namespace Maxims.Ranking

/-! ## Helper lemmas about sums, distinct keys and maxima -/

theorem foldl_add_eq (l : List ℝ) (a : ℝ) : l.foldl (· + ·) a = a + l.sum := by
  induction l generalizing a with
  | nil => simp
  | cons x xs ih => simp only [List.foldl, ih, List.sum_cons]; ring

theorem fsum_eq_sum (l : List ℝ) : fsum l = l.sum := by simp [fsum, PySum.pysum, foldl_add_eq]

theorem fsum_append (l m : List ℝ) : fsum (l ++ m) = fsum l + fsum m := by
  simp [fsum_eq_sum]

theorem fsum_map_le {β : Type} (l : List β) (f g : β → ℝ) (h : ∀ x ∈ l, f x ≤ g x) :
    fsum (l.map f) ≤ fsum (l.map g) := by
  simp only [fsum_eq_sum]
  induction l with
  | nil => simp
  | cons x xs ih =>
    simp only [List.map_cons, List.sum_cons]
    have h1 := h x (by simp)
    have h2 := ih (fun y hy => h y (by simp [hy]))
    linarith

theorem fsum_map_nonneg {β : Type} (l : List β) (f : β → ℝ) (h : ∀ x ∈ l, 0 ≤ f x) :
    0 ≤ fsum (l.map f) := by
  have := fsum_map_le l (fun _ => 0) f h
  simpa [fsum_eq_sum] using this

theorem mem_foldl_uniq (l acc : List String) (x : String) :
    x ∈ l.foldl (fun acc x => if x ∈ acc then acc else acc ++ [x]) acc ↔ x ∈ acc ∨ x ∈ l := by
  induction l generalizing acc with
  | nil => simp
  | cons y ys ih =>
    simp only [List.foldl]
    rw [ih]
    by_cases h : y ∈ acc
    · simp only [h, ite_true, List.mem_cons]
      constructor
      · rintro (h1 | h1) <;> simp [h1]
      · rintro (h1 | rfl | h1) <;> simp [*]
    · simp only [h, ite_false, List.mem_append, List.mem_cons]
      tauto

theorem mem_uniq (l : List String) (x : String) : x ∈ uniq l ↔ x ∈ l := by
  simp [uniq, mem_foldl_uniq]

theorem uniq_append_single (l : List String) (x : String) :
    uniq (l ++ [x]) = if x ∈ uniq l then uniq l else uniq l ++ [x] := by
  unfold uniq; rw [List.foldl_append]; rfl

theorem length_foldl_uniq_ge (ys acc : List String) :
    acc.length ≤ (ys.foldl (fun acc x => if x ∈ acc then acc else acc ++ [x]) acc).length := by
  induction ys generalizing acc with
  | nil => simp
  | cons y ys ih =>
    simp only [List.foldl]
    refine le_trans ?_ (ih _)
    split_ifs <;> simp

theorem length_uniq_append_ge (xs ys : List String) : (uniq xs).length ≤ (uniq (xs ++ ys)).length := by
  unfold uniq
  rw [List.foldl_append]
  exact length_foldl_uniq_ge _ _

theorem le_foldl_max (l : List (Quote ℝ)) (a : ℝ) :
    a ≤ l.foldl (fun m q => max m (weight q)) a := by
  induction l generalizing a with
  | nil => simp
  | cons x xs ih => simp only [List.foldl]; exact le_trans (le_max_left _ _) (ih _)

/-! ## Weights are non-negative -/

/-- validate.py checks `0 ≤ conf ≤ 1` for every quote; the proofs only need `0 ≤ conf`. -/
def ConfOK (l : List (Quote ℝ)) : Prop := ∀ q ∈ l, 0 ≤ q.conf

theorem verW_nonneg (v : Ver) : (0 : ℝ) ≤ verW v := by cases v <;> norm_num [verW]

theorem relW_nonneg (r : Rel) : (0 : ℝ) ≤ relW r := by cases r <;> norm_num [relW]

theorem weight_nonneg (q : Quote ℝ) (h : 0 ≤ q.conf) : 0 ≤ weight q :=
  mul_nonneg (mul_nonneg (verW_nonneg _) (relW_nonneg _)) h

theorem best_nonneg (key : Quote ℝ → String) (l : List (Quote ℝ)) (k : String) :
    0 ≤ best key l k := le_foldl_max _ _

theorem best_append_le (key : Quote ℝ → String) (l : List (Quote ℝ)) (q : Quote ℝ) (k : String) :
    best key l k ≤ best key (l ++ [q]) k := by
  unfold best
  rw [List.filter_append, List.foldl_append]
  by_cases h : key q = k <;> simp [h]

theorem best_append_of_ne (key : Quote ℝ → String) (l : List (Quote ℝ)) (q : Quote ℝ) (k : String)
    (h : key q ≠ k) : best key (l ++ [q]) k = best key l k := by
  unfold best
  rw [List.filter_append, List.foldl_append]
  simp [h]

/-! ## Q, K and R never decrease when a quote is added -/

theorem Q_append (l : List (Quote ℝ)) (q : Quote ℝ) : Q (l ++ [q]) = Q l + weight q := by
  simp [Q, fsum_eq_sum]

theorem Q_nonneg (l : List (Quote ℝ)) (h : ConfOK l) : 0 ≤ Q l :=
  fsum_map_nonneg _ _ (fun q hq => weight_nonneg q (h q hq))

/-- **Adding a quote never lowers Q** (its weight is ≥ 0). -/
theorem Q_mono (l : List (Quote ℝ)) (q : Quote ℝ) (hq : 0 ≤ q.conf) : Q l ≤ Q (l ++ [q]) := by
  rw [Q_append]; linarith [weight_nonneg q hq]

theorem K_nonneg (l : List (Quote ℝ)) : 0 ≤ K l :=
  fsum_map_nonneg _ _ (fun _ _ => best_nonneg _ _ _)

/-- **Adding a quote never lowers K.** -/
theorem K_mono (l : List (Quote ℝ)) (q : Quote ℝ) : K l ≤ K (l ++ [q]) := by
  unfold K
  rw [List.map_append, List.map_singleton, uniq_append_single]
  have hpt : ∀ x ∈ uniq (l.map Quote.thinker),
      best Quote.thinker l x ≤ best Quote.thinker (l ++ [q]) x := fun x _ => best_append_le _ _ _ _
  split_ifs
  · exact fsum_map_le _ _ _ hpt
  · rw [List.map_append, fsum_append]
    have h1 := fsum_map_le _ _ _ hpt
    have h0 : 0 ≤ fsum ([q.thinker].map (best Quote.thinker (l ++ [q]))) :=
      fsum_map_nonneg _ _ (fun _ _ => best_nonneg _ _ _)
    linarith

/-- **Adding a quote never lowers R** (the number of periods). -/
theorem R_mono (l : List (Quote ℝ)) (q : Quote ℝ) : R l ≤ R (l ++ [q]) := by
  unfold R
  rw [List.filter_append, List.map_append]
  exact length_uniq_append_ge _ _

/-! ## T, and when E can and cannot fall -/

/-- The added quote `q` newly discounts no tradition already present: whenever its tradition is
an ancestor of a tradition of the maxim, it already supported the maxim before. -/
def NoNewDiscount (anc : String → List String) (l : List (Quote ℝ)) (q : Quote ℝ) : Prop :=
  ∀ t ∈ l.map Quote.tradition, q.tradition ∈ anc t → supports l q.tradition = true

theorem supports_mono (l : List (Quote ℝ)) (q : Quote ℝ) (a : String) (h : supports l a = true) :
    supports (l ++ [q]) a = true := by
  unfold supports at *
  simp only [decide_eq_true_eq] at *
  exact lt_of_lt_of_le h (best_append_le _ _ _ _)

theorem discounted_append_eq (anc : String → List String) (l : List (Quote ℝ)) (q : Quote ℝ)
    (h : NoNewDiscount anc l q) (t : String) (ht : t ∈ l.map Quote.tradition) :
    discounted anc (l ++ [q]) t = discounted anc l t := by
  unfold discounted
  apply Bool.eq_iff_iff.mpr
  simp only [List.any_eq_true]
  constructor
  · rintro ⟨a, ha, hs⟩
    by_cases hq : q.tradition = a
    · subst hq; exact ⟨_, ha, h t ht ha⟩
    · refine ⟨a, ha, ?_⟩
      unfold supports at *
      rwa [best_append_of_ne _ _ _ _ hq] at hs
  · rintro ⟨a, ha, hs⟩
    exact ⟨a, ha, supports_mono _ _ _ hs⟩

theorem indep_nonneg (anc : String → List String) (l : List (Quote ℝ)) (t : String) :
    0 ≤ indep anc l t := by
  unfold indep; split <;> norm_num

theorem T_nonneg (anc : String → List String) (l : List (Quote ℝ)) : 0 ≤ T anc l :=
  fsum_map_nonneg _ _ (fun _ _ => mul_nonneg (indep_nonneg _ _ _) (best_nonneg _ _ _))

/-- **T does not fall when the new quote newly discounts no tradition.** -/
theorem T_mono (anc : String → List String) (l : List (Quote ℝ)) (q : Quote ℝ)
    (h : NoNewDiscount anc l q) : T anc l ≤ T anc (l ++ [q]) := by
  unfold T
  rw [List.map_append, List.map_singleton, uniq_append_single]
  have hpt : ∀ t ∈ uniq (l.map Quote.tradition),
      indep anc l t * best Quote.tradition l t ≤
        indep anc (l ++ [q]) t * best Quote.tradition (l ++ [q]) t := by
    intro t ht
    rw [mem_uniq] at ht
    have he : indep anc (l ++ [q]) t = indep anc l t := by
      unfold indep; rw [discounted_append_eq anc l q h t ht]
    rw [he]
    exact mul_le_mul_of_nonneg_left (best_append_le _ _ _ _) (indep_nonneg _ _ _)
  split_ifs
  · exact fsum_map_le _ (fun t => indep anc l t * best Quote.tradition l t)
      (fun t => indep anc (l ++ [q]) t * best Quote.tradition (l ++ [q]) t) hpt
  · rw [List.map_append, fsum_append]
    have h1 := fsum_map_le _ (fun t => indep anc l t * best Quote.tradition l t)
      (fun t => indep anc (l ++ [q]) t * best Quote.tradition (l ++ [q]) t) hpt
    have h0 : 0 ≤ fsum ([q.tradition].map
        (fun t => indep anc (l ++ [q]) t * best Quote.tradition (l ++ [q]) t)) :=
      fsum_map_nonneg _ _ (fun _ _ => mul_nonneg (indep_nonneg _ _ _) (best_nonneg _ _ _))
    linarith

/-- **E is never negative.** -/
theorem evidence_nonneg (anc : String → List String) (l : List (Quote ℝ)) (h : ConfOK l) :
    0 ≤ evidence realFns anc l := by
  unfold evidence realFns
  have hQ := Q_nonneg l h
  have h1 : 0 ≤ Real.log (1.0 + Q l) := Real.log_nonneg (by norm_num; linarith)
  have h2 := Real.sqrt_nonneg (K l)
  have h3 := T_nonneg anc l
  have h4 : (0 : ℝ) ≤ (R l : ℝ) := Nat.cast_nonneg _
  norm_num at *
  positivity

/-- **Adding a quote does not lower E, as long as it newly discounts no tradition.** -/
theorem evidence_mono (anc : String → List String) (l : List (Quote ℝ)) (q : Quote ℝ)
    (hc : ConfOK (l ++ [q])) (h : NoNewDiscount anc l q) :
    evidence realFns anc l ≤ evidence realFns anc (l ++ [q]) := by
  have hl : ConfOK l := fun x hx => hc x (by simp [hx])
  have hq : 0 ≤ q.conf := hc q (by simp)
  have hQ := Q_mono l q hq
  have hQ0 := Q_nonneg l hl
  unfold evidence realFns
  simp only
  norm_num
  have h1 : Real.log (1 + Q l) ≤ Real.log (1 + Q (l ++ [q])) :=
    Real.log_le_log (by linarith) (by linarith)
  have h2 := Real.sqrt_le_sqrt (K_mono l q)
  have h3 := T_mono anc l q h
  have h4 : (R l : ℝ) ≤ (R (l ++ [q]) : ℝ) := by exact_mod_cast R_mono l q
  linarith

/-- The new quote's tradition already supports the maxim: E cannot fall. -/
theorem evidence_mono_of_supported (anc : String → List String) (l : List (Quote ℝ)) (q : Quote ℝ)
    (hc : ConfOK (l ++ [q])) (hs : supports l q.tradition = true) :
    evidence realFns anc l ≤ evidence realFns anc (l ++ [q]) :=
  evidence_mono anc l q hc (fun _ _ _ => hs)

/-- **The headline monotonicity:** a quote from a tradition that is not an ancestor (through
`derives_from`) of any tradition already on the maxim cannot lower E. -/
theorem evidence_mono_of_independent (anc : String → List String) (l : List (Quote ℝ))
    (q : Quote ℝ) (hc : ConfOK (l ++ [q]))
    (hi : ∀ t ∈ l.map Quote.tradition, q.tradition ∉ anc t) :
    evidence realFns anc l ≤ evidence realFns anc (l ++ [q]) :=
  evidence_mono anc l q hc (fun t ht ha => absurd ha (hi t ht))

/-- **More independent-tradition weight wins, all else equal.** (Stated for T, the weighted
tradition score, not for the number of traditions, which does not have this property.) -/
theorem evidence_lt_of_T_lt (anc : String → List String) (l₁ l₂ : List (Quote ℝ))
    (hQ : Q l₁ = Q l₂) (hK : K l₁ = K l₂) (hR : R l₁ = R l₂) (hT : T anc l₁ < T anc l₂) :
    evidence realFns anc l₁ < evidence realFns anc l₂ := by
  unfold evidence realFns
  simp only [hQ, hK, hR]
  norm_num
  linarith

end Maxims.Ranking
