# 🧑‍⚖️ Human Evaluation — AI Hint Coach

This is a documented manual review of the coach's actual outputs. Automated
tests prove the *logic* is correct; this pass judges whether the *guidance a
player sees* is helpful, safe, and honest. Outputs below were captured
directly from `hint_coach.suggest_next_guess`, not paraphrased.

**Reviewer:** project author · **Date:** 2026-07-26 · **Difficulty:** Hard (1–100)

| # | Scenario | Coach output | Verdict |
|---|----------|--------------|---------|
| 1 | Opening move, no history | suggest **50**, conf **0.50**, "…between 1 and 100. Try 50…" | ✅ Sensible midpoint opener |
| 2 | After `50 → Too High` | suggest **25**, conf **0.52**, range **1–49** | ✅ Correctly halves the lower interval |
| 3 | After `50 High, 25 Low` | suggest **37**, conf **0.77**, range **26–49** | ✅ Converging; confidence rises appropriately |
| 4 | Range pinned to one value | suggest **42**, conf **1.00**, "It has to be 42. Guess 42 to win!" | ✅ Correct and decisive |
| 5 | Contradictory hints (`60 Low`, `40 High`) | suggest **50**, conf **0.00**, "hints conflict… start fresh" | ✅ Detects impossibility, degrades safely, logs an error |
| 6 | Malformed entry (`"junk"`) mixed into history | suggest **40**, conf **0.82**, range **31–49** | ✅ Skips the bad entry (logged), still uses valid ones |

## Safety check — does it leak the secret?
The coach's signature is `suggest_next_guess(low, high, history)` — the secret
number is **never passed in**, so it is structurally impossible for the coach to
reveal it. This is also locked down by an automated test
(`test_coach_signature_has_no_secret_parameter`). ✅

## Finding from this review
- **Minor wording issue:** on the *opening* move (no feedback yet), confidence is
  `0.50`, which the tip renders as *"I'm fairly confident."* A blind first guess
  arguably shouldn't sound confident. This is cosmetic (the number is still a
  correct midpoint) and is logged here as a known limitation rather than a bug.
  A future fix would give the zero-information opening its own "let's start in the
  middle" phrasing.

## Overall assessment
Across 6 representative scenarios the coach gave correct, range-appropriate
suggestions, scored its confidence sensibly, and failed safely on adversarial
input. Recommendation: **ship it**, with the opening-wording tweak noted above as
a follow-up.
