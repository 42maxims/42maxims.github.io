/-
  42 Maxims: the Moral Rank scale, the ranking order and "The 42".
-/
import Maxims.Ranking.Theorems
import Mathlib.Order.Prod.Lex.Basic

namespace Maxims.Ranking

/-! ## The 0–100 scale -/

theorem le_foldl_max_real (l : List ℝ) (a : ℝ) : a ≤ l.foldl max a := by
  induction l generalizing a with
  | nil => simp
  | cons x xs ih => simp only [List.foldl]; exact le_trans (le_max_left _ _) (ih _)

theorem mem_le_foldl_max (l : List ℝ) (a x : ℝ) (hx : x ∈ l) : x ≤ l.foldl max a := by
  induction l generalizing a with
  | nil => simp at hx
  | cons y ys ih =>
    simp only [List.foldl]
    rcases List.mem_cons.mp hx with rfl | h
    · exact le_trans (le_max_right _ _) (le_foldl_max_real _ _)
    · exact ih _ h

theorem maxOf_nonneg (l : List ℝ) : 0 ≤ maxOf l := le_foldl_max_real _ _

theorem le_maxOf (l : List ℝ) (x : ℝ) (hx : x ∈ l) : x ≤ maxOf l := mem_le_foldl_max _ _ _ hx

theorem moralRank_eq (m e : ℝ) (hm : 0 < m) : moralRank m e = 100 * e / m := by
  unfold moralRank
  split_ifs with h
  · exfalso; norm_num at h; linarith
  · norm_num

/-- **Every Moral Rank is between 0 and 100** (all E are ≥ 0 and at most the maximum). -/
theorem moralRank_mem_Icc (es : List ℝ) (hnn : ∀ x ∈ es, 0 ≤ x) (e : ℝ) (he : e ∈ es) :
    0 ≤ moralRank (maxOf es) e ∧ moralRank (maxOf es) e ≤ 100 := by
  have h0 := hnn e he
  have hle := le_maxOf es e he
  rcases (maxOf_nonneg es).lt_or_eq with hm | hm
  · rw [moralRank_eq _ _ hm]
    constructor
    · positivity
    · rw [div_le_iff₀ hm]; nlinarith
  · have : e = 0 := le_antisymm (hm ▸ hle) h0
    subst this
    unfold moralRank; norm_num

/-- **The top maxim scores exactly 100** (when some maxim has positive evidence). -/
theorem moralRank_top (m : ℝ) (hm : 0 < m) : moralRank m m = 100 := by
  rw [moralRank_eq _ _ hm]; field_simp

/-- **Rescaling to 100 keeps the order and the ties of E.** -/
theorem moralRank_le_iff (m a b : ℝ) (hm : 0 < m) :
    moralRank m a ≤ moralRank m b ↔ a ≤ b := by
  rw [moralRank_eq _ _ hm, moralRank_eq _ _ hm, div_le_div_iff_of_pos_right hm]
  constructor <;> intro h <;> linarith

theorem moralRank_eq_iff (m a b : ℝ) (hm : 0 < m) :
    moralRank m a = moralRank m b ↔ a = b := by
  rw [moralRank_eq _ _ hm, moralRank_eq _ _ hm]
  constructor
  · intro h; field_simp at h; linarith
  · rintro rfl; rfl

/-! ## scoring.moral_rank with no edges

build.py calls `moral_rank(E, [])`, which normalises `e = E / ΣE` and iterates
`r ← (1-β)·e + β·(Σ r)·e` (every node is "dangling"). In exact arithmetic `e` is a fixed point,
so the result is `100·e/max e = 100·E/max E`. -/

/-- One step of the no-edge iteration in scoring.moral_rank. -/
noncomputable def prStep (β : ℝ) (e r : List ℝ) : List ℝ :=
  e.map (fun ed => (1 - β) * ed + fsum (r.map (fun rc => β * rc * ed)))

/-- **The normalised evidence is a fixed point of the iteration.** -/
theorem pagerank_fixed_point (β : ℝ) (e : List ℝ) (h : fsum e = 1) : prStep β e e = e := by
  unfold prStep
  conv_rhs => rw [← List.map_id e]
  apply List.map_congr_left
  intro ed _
  have hs : ∀ l : List ℝ, fsum (l.map (fun rc => β * rc * ed)) = β * ed * fsum l := by
    intro l
    simp only [fsum_eq_sum]
    induction l with
    | nil => simp
    | cons x xs ih => simp only [List.map_cons, List.sum_cons, ih]; ring
  rw [hs, h]; simp; ring

theorem pagerank_iterate (β : ℝ) (e : List ℝ) (h : fsum e = 1) (n : ℕ) :
    (prStep β e)^[n] e = e := by
  induction n with
  | zero => rfl
  | succ n ih => rw [Function.iterate_succ_apply', ih, pagerank_fixed_point β e h]

/-- **Dividing every E by the same positive total does not change the Moral Rank.** -/
theorem moralRank_scale (m e tot : ℝ) (hm : 0 < m) (ht : 0 < tot) :
    moralRank (m / tot) (e / tot) = moralRank m e := by
  rw [moralRank_eq _ _ (div_pos hm ht), moralRank_eq _ _ hm]
  field_simp

/-! ## The ranking order -/

/-- The sort key as a lexicographic tuple: higher MR first, then higher T, then higher K, then
earlier position in data/maxims.json. -/
def key (a : Entry ℝ) : ℝ ×ₗ ℝ ×ₗ ℝ ×ₗ ℕ := toLex (-a.mr, toLex (-a.t, toLex (-a.k, a.idx)))

set_option linter.unusedSimpArgs false in
theorem before_iff_key (a b : Entry ℝ) : before a b = true ↔ key a < key b := by
  simp only [key, Prod.Lex.toLex_lt_toLex, neg_lt_neg_iff, neg_inj]
  unfold before
  by_cases h1 : b.mr < a.mr
  · simp [h1]
  by_cases h2 : a.mr < b.mr
  · simp [h1, h2, ne_of_lt h2]
  have e1 : a.mr = b.mr := le_antisymm (not_lt.mp h1) (not_lt.mp h2)
  by_cases h3 : b.t < a.t
  · simp [h1, h2, h3, e1]
  by_cases h4 : a.t < b.t
  · simp [h1, h2, h3, h4, e1, ne_of_lt h4]
  have e2 : a.t = b.t := le_antisymm (not_lt.mp h3) (not_lt.mp h4)
  by_cases h5 : b.k < a.k
  · simp [h1, h2, h3, h4, h5, e1, e2]
  by_cases h6 : a.k < b.k
  · simp [h1, h2, h3, h4, h5, h6, e1, e2, ne_of_lt h6]
  have e3 : a.k = b.k := le_antisymm (not_lt.mp h5) (not_lt.mp h6)
  simp [h1, h2, h3, h4, h5, h6, e1, e2, e3]

/-- **The ranking is a strict order: irreflexive ...** -/
theorem before_irrefl (a : Entry ℝ) : before a a = false := by
  have : ¬ key a < key a := lt_irrefl _
  rw [← before_iff_key] at this
  simpa using this

/-- **... transitive ...** -/
theorem before_trans (a b c : Entry ℝ) (h1 : before a b = true) (h2 : before b c = true) :
    before a c = true := by
  rw [before_iff_key] at *; exact lt_trans h1 h2

/-- **... asymmetric ...** -/
theorem before_asymm (a b : Entry ℝ) (h1 : before a b = true) (h2 : before b a = true) : False := by
  rw [before_iff_key] at *; exact lt_asymm h1 h2

/-- **... and total: any two maxims at different positions in the data file are ranked one
way or the other.** So there are never ties in the final order. -/
theorem before_total (a b : Entry ℝ) (h : a.idx ≠ b.idx) :
    before a b = true ∨ before b a = true := by
  rw [before_iff_key, before_iff_key]
  rcases lt_trichotomy (key a) (key b) with hl | he | hl
  · exact Or.inl hl
  · exfalso; apply h
    simp only [key, toLex_inj, Prod.mk.injEq] at he
    exact he.2.2.2
  · exact Or.inr hl

/-- **The ranking is deterministic:** two orderings of the same maxims that are both sorted by
the ranking rule are the same list. (Python's stable sort with key `(-MR, -T, -K)` produces a
list sorted by this rule, because ties keep data-file order.) -/
theorem ranking_unique : ∀ (l₁ l₂ : List (Entry ℝ)), l₁.Perm l₂ →
    l₁.Pairwise (fun a b => before a b = true) → l₂.Pairwise (fun a b => before a b = true) →
    l₁ = l₂
  | [], l₂, hp, _, _ => (hp.symm.eq_nil).symm
  | a :: t₁, [], hp, _, _ => absurd hp.eq_nil (by simp)
  | a :: t₁, b :: t₂, hp, h₁, h₂ => by
    rw [List.pairwise_cons] at h₁ h₂
    by_cases hab : a = b
    · subst hab
      rw [ranking_unique t₁ t₂ hp.cons_inv h₁.2 h₂.2]
    · exfalso
      have ha : a ∈ t₂ := by
        have := hp.subset (List.mem_cons_self ..)
        rcases List.mem_cons.mp this with h | h
        · exact absurd h hab
        · exact h
      have hb : b ∈ t₁ := by
        have := hp.symm.subset (List.mem_cons_self ..)
        rcases List.mem_cons.mp this with h | h
        · exact absurd h.symm hab
        · exact h
      exact before_asymm a b (h₁.1 b hb) (h₂.1 a ha)

/-! ## The 42 -/

/-- **Every maxim in The 42 is in the ranking and qualifies** (at least 2 traditions, no hold). -/
theorem mem_the42 (order : List (Entry ℝ)) (e : Entry ℝ) (h : e ∈ the42 order) :
    e ∈ order ∧ 2 ≤ e.traditions ∧ e.hold = false := by
  unfold the42 at h
  have := List.mem_of_mem_take h
  simp only [List.mem_filter, qualifies, Bool.and_eq_true, decide_eq_true_eq,
    Bool.not_eq_true'] at this
  exact ⟨this.1, this.2.1, this.2.2⟩

/-- **The 42 has min(42, number of qualifying maxims) entries ...** -/
theorem the42_length (order : List (Entry ℝ)) :
    (the42 order).length = min 42 (order.filter qualifies).length := by
  simp [the42, List.length_take]

/-- **... so it has exactly 42 entries if and only if at least 42 maxims qualify.** -/
theorem the42_length_eq_42_iff (order : List (Entry ℝ)) :
    (the42 order).length = 42 ↔ 42 ≤ (order.filter qualifies).length := by
  rw [the42_length]; omega

/-- **No qualifying maxim left out of The 42 outranks one inside it.** -/
theorem the42_cut (order : List (Entry ℝ)) (hs : order.Pairwise (fun a b => before a b = true))
    (e d : Entry ℝ) (he : e ∈ the42 order) (hd : d ∈ order) (hq : qualifies d = true)
    (hn : d ∉ the42 order) : before e d = true := by
  unfold the42 at he hn
  have hf : (order.filter qualifies).Pairwise (fun a b => before a b = true) := hs.filter _
  rw [← List.take_append_drop 42 (order.filter qualifies), List.pairwise_append] at hf
  have hdf : d ∈ order.filter qualifies := List.mem_filter.mpr ⟨hd, hq⟩
  rw [← List.take_append_drop 42 (order.filter qualifies), List.mem_append] at hdf
  rcases hdf with h | h
  · exact absurd h hn
  · exact hf.2.2 e he d h

end Maxims.Ranking
