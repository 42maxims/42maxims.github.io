/-
  Prints the axioms every listed theorem depends on. CI fails if any depends on `sorryAx`.
  Expected: only Lean's standard `propext`, `Classical.choice` and `Quot.sound` (or none).
  tests/test_formal.py checks that this list matches lean/theorems.json.
-/
import Maxims

#print axioms Maxims.Ranking.Q_mono
#print axioms Maxims.Ranking.K_mono
#print axioms Maxims.Ranking.R_mono
#print axioms Maxims.Ranking.evidence_nonneg
#print axioms Maxims.Ranking.evidence_mono
#print axioms Maxims.Ranking.evidence_mono_of_independent
#print axioms Maxims.Ranking.evidence_mono_of_supported
#print axioms Maxims.Ranking.adding_quote_can_lower_evidence
#print axioms Maxims.Ranking.not_evidence_always_mono
#print axioms Maxims.Ranking.evidence_lt_of_T_lt
#print axioms Maxims.Ranking.moralRank_mem_Icc
#print axioms Maxims.Ranking.moralRank_top
#print axioms Maxims.Ranking.moralRank_le_iff
#print axioms Maxims.Ranking.moralRank_eq_iff
#print axioms Maxims.Ranking.pagerank_fixed_point
#print axioms Maxims.Ranking.moralRank_scale
#print axioms Maxims.Ranking.before_trans
#print axioms Maxims.Ranking.before_irrefl
#print axioms Maxims.Ranking.before_total
#print axioms Maxims.Ranking.ranking_unique
#print axioms Maxims.Ranking.mem_the42
#print axioms Maxims.Ranking.the42_length_eq_42_iff
#print axioms Maxims.Ranking.the42_cut
#print axioms Maxims.Deontic.tellTheTruth_of_goldenRule
#print axioms Maxims.Deontic.dontBackbite_of_goldenRule
#print axioms Maxims.Deontic.doNoHarm_of_goldenRule
#print axioms Maxims.Deontic.keepYourWord_of_goldenRule
#print axioms Maxims.Deontic.overcomeHatredWithLove_of_goldenRule
#print axioms Maxims.Deontic.golden_rule_alone_entails_none
#print axioms Maxims.Deontic.golden_rule_mixed_wishes_conflict
#print axioms Maxims.Deontic.deontic_model_consistent
#print axioms Maxims.Deontic.Speech.truthful_vs_kind_conflict
#print axioms Maxims.Deontic.Speech.truthful_vs_harmless_conflict
#print axioms Maxims.Deontic.Speech.site_wording_consistent
#print axioms Maxims.Deontic.Speech.do_no_harm_unsatisfiable_when_warning_needed
#print axioms Maxims.Deontic.Speech.warning_conflict
#print axioms Maxims.Deontic.Speech.prioritised_consistent
#print axioms Maxims.Deontic.Justice.forgive_vs_justice_conflict
#print axioms Maxims.Deontic.Justice.forgive_vs_defend_conflict
#print axioms Maxims.Deontic.Justice.mercy_and_justice_consistent
#print axioms Maxims.Deontic.Justice.boundary_is_redress
