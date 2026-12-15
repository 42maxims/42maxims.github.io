# Lean 4 formalization of 42 Maxims

This folder holds a Lean 4 project that machine-checks two things about [42 Maxims](https://42maxims.com).
The plain-language list of theorems is on the site at [42maxims.com/formal/](https://42maxims.com/formal/) and, as data, in [theorems.json](theorems.json).

> **Disclaimer.** These proofs are about *logical structure*: how the ranking is computed, and what follows from what when a few maxims are written as precise rules. They do **not** prove that any maxim is true, wise or good. Moral Rank measures how widely traditions agree on an idea, not whether the idea is right.

## Files

| File | What it is |
|---|---|
| `Maxims/Ranking/Model.lean` | Part A: port of the scoring in `scoring.py` and the ordering and "The 42" selection in `build.py`, generic in the number type |
| `Maxims/Ranking/Theorems.lean` | Part A: monotonicity results for Q, K, R and E, under stated conditions |
| `Maxims/Ranking/Counterexample.lean` | Part A: a proof that adding a quote *can* lower E, because of the `derives_from` discount |
| `Maxims/Ranking/Order.lean` | Part A: the 0-100 scale, the ranking order and the properties of The 42 |
| `Maxims/Ranking/Eval.lean`, `Main.lean` | Part A: `lake exe scores` runs the model in IEEE doubles on `data/maxims.json` |
| `scripts/check_against_python.py` | Differential test: the Lean output against `scoring.py` on the real data |
| `Maxims/Deontic/GoldenRule.lean` | Part B: golden rule, conditional derivations, and what does not follow |
| `Maxims/Deontic/Speech.lean` | Part B: honesty vs kindness vs harm (`tell-the-truth`, `guard-your-tongue`, `do-no-harm`) |
| `Maxims/Deontic/Justice.lean` | Part B: mercy vs justice (`forgiveness`, `defend-the-vulnerable`, `justice`) |
| `theorems.json` | Every theorem below, in plain English, with its file and kind; `build.py` builds `/formal/` from it |
| `Audit.lean` | Prints the axioms each theorem uses; CI fails if any uses `sorry` |

Toolchain: Lean `v4.36.0` and Mathlib `v4.36.0`, pinned in `lean-toolchain` and `lake-manifest.json`. Mathlib is used for the real numbers, logarithms and square roots that the ranking formula needs. No new axioms are declared anywhere; every maxim and norm is a definition.

## Part A: the ranking procedure (closes issue #21)

**Proved (properties):**
- Adding a quote never lowers Q (weighted quotes), K (weighted thinkers) or R (time periods).
- E is never negative.
- Adding a quote cannot lower E unless its tradition newly halves another tradition's weight through `derives_from`: that is, E cannot fall if the new tradition has no `derives_from` link to the maxim's traditions, or already supports the maxim.
- With Q, K and R equal, a higher independent-tradition weight T gives a higher E (stated for T, not for the number of traditions).
- Every Moral Rank is between 0 and 100, and the top maxim is exactly 100. Rescaling to 100 keeps the order and the ties of E. With no links between maxims, `scoring.moral_rank`'s iteration settles on `100 x E / max E`.
- The ranking rule (higher Moral Rank, then higher T, then higher K, then earlier position in `data/maxims.json`) is a strict, total order, so the ranking is unique and deterministic.
- Every maxim in The 42 has at least 2 traditions and no hold flag; The 42 has exactly 42 entries if and only if at least 42 maxims qualify; no qualifying maxim left out ranks above one inside it.

**Proved counterexample:** because a tradition that is an ancestor of another through `derives_from` halves that descendant's weight, adding a quote *can* lower E. The example adds a weak Greek-philosophy quote to a maxim backed by a Stoic quote (Stoicism derives from Greek philosophy). So "adding a quote never lowers a maxim's score" is false, and we do not claim it.

**Agreement with the code:** the model is generic in the number type. Over the reals it is what the theorems talk about. Run with `Float` by `lake exe scores`, it mirrors Python's arithmetic, including the compensated summation that Python 3.12+ uses for `sum()`. `scripts/check_against_python.py` checks that the result matches `scoring.py` bit for bit on every maxim's Q, K, T, R, E and Moral Rank, and that the full order and The 42 are the same.

**Differences from `scoring.py`:**
- The final tie-break is the position in `data/maxims.json`, because `build.py` sorts with Python's stable sort on `(-MR, -T, -K)`. It is not sorted by slug.
- The weights `W_Q = W_K = 1.0` are left out of E, since multiplying by 1.0 changes nothing.
- The theorems use exact real arithmetic; Python uses floating point. The differential test bridges that on the real data, but it is a test, not a proof.

## Part B: a small deontic model of person-to-person maxims

Ten maxims are modelled, by slug: `golden-rule`, `tell-the-truth`, `dont-backbite`, `do-no-harm`, `keep-your-word`, `overcome-hatred-with-love`, `guard-your-tongue`, `forgiveness`, `justice`, `defend-the-vulnerable`. Inner attitudes such as "everything passes" or "be patient" are left out on purpose.

- **Conditional derivations.** From the golden rule, plus one bridging assumption about what people want, we derive:
  - don't lie ("no one wants to be deceived");
  - don't backbite ("no one wants to be spoken ill of behind their back");
  - do no harm ("no one wants to be harmed");
  - keep your word ("no one wants promises to them broken");
  - overcome hatred with love ("no one wants retaliation" and "everyone wants help", using both forms of the golden rule).

  **The golden rule alone does not prove any of these.** That is itself proved (`golden_rule_alone_entails_none`): in a model where nobody minds anything, both forms of the golden rule hold, but lying, backbiting, harm and broken promises are all allowed.
- **Conflicts (these prove False).** Read without conditions, some maxims contradict each other:
  - "always answer truthfully" against "always speak kindly";
  - "always answer truthfully" against "never cause harm";
  - "do no harm" read as absolute, when a needed warning would hurt;
  - don't lie + speak kindly or keep silent + warn when needed, in that same case;
  - "forgive" read as letting the whole matter go, against "do what is just";
  - the same reading of forgiveness against defending the vulnerable;
  - the two forms of the golden rule, if someone both wants and does not want the same act.
- **Consistency.** Each of these sets has an explicit, finite model:
  - the golden rule, all the bridging assumptions and the five derived maxims together;
  - as the site words them ("or at least don't lie", "or keep silent"), honesty, kindness and do-no-harm, when silence is harmless;
  - a stated priority (never lie, then warn when needed, then speak kindly or keep silent) for every situation;
  - forgiving personally (no revenge, no grudge), doing what is just (redress) and defending the vulnerable.

  The priorities and readings are modelling choices: we show that they are consistent, not that they are right.

We use no global `axiom` declarations. Each maxim is a definition, and every result is a theorem of the form "if these norms and assumptions hold, then ..." or "this set has a model". So a bad reading cannot make the whole environment inconsistent. There is no `sorry`, and the build treats any warning as an error.

## Check it yourself

```
cd lean
lake exe cache get   # download prebuilt Mathlib (needs elan)
lake build           # checks every proof
lake env lean Audit.lean
lake exe scores ../data/maxims.json > /tmp/lean-scores.json
python3 scripts/check_against_python.py /tmp/lean-scores.json
```

The `lean` GitHub Actions workflow runs all of this when `lean/`, `scoring.py` or `data/maxims.json` changes. If the scoring or ordering changes, the Lean model must be updated to match.
