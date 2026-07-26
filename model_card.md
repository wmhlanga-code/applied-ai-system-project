# Model Card — Game Glitch Investigator AI Hint Coach

## Overview
The "model" here is a **deterministic, rule-based hint coach** (`hint_coach.py`)
augmented with retrieval (`retriever.py`), a planning agent (`agent.py`), and
tone specialization (`personas.py`). It is intentionally **LLM-free** for full
reproducibility — the same inputs always produce the same outputs, with no API
key or network access required.

- **Task:** Given a number-guessing game's range and the player's guess
  history, recommend the next guess, a confidence score, and coaching text.
- **Inputs:** `low`, `high`, `history` of `(guess, outcome)` pairs, optional
  `retriever`, `difficulty`, and `persona`.
- **Outputs:** suggestion, inferred range, confidence (0–1), a tip, and a
  cited knowledge-base passage.

## Intended use & out-of-scope
- **Intended:** in-game coaching for the Streamlit guessing game; a teaching
  example of deterministic RAG / agentic / specialization patterns.
- **Out of scope:** it never receives the secret number and cannot reveal it;
  it is not a general-purpose language model.

---

## Specialization: baseline vs. specialized output (measurable)

The coach renders the **same underlying recommendation** in four constrained
tones. The differences are **measured**, not asserted — `personas.style_metrics`
computes caps ratio, average word length, and exclamation count, and
`personas.divergence_from_baseline` computes Jaccard vocabulary distance from
the neutral baseline.

Input: `suggest_next_guess(1, 100, [(50,"Too High"),(25,"Too Low")], difficulty="Normal")`

| Persona | Output | caps_ratio | avg_word_len | exclamations | divergence |
|---|---|---|---|---|---|
| `baseline` | I'm very confident: the number is between 26 and 49. Try 37 to cut the remaining range roughly in half. | 0.027 | 4.41 | 0 | 0.000 |
| `encourager` | Nice work narrowing it down! 🙌 The answer is somewhere between 26 and 49. Try 37 next — you're closing in! 💪 | 0.041 | 4.69 | 2 | 0.769 |
| `analyst` | Range [26, 49], 24 candidates. Optimal next = 37 (median). Confidence 77%. | 0.071 | 7.00 | 0 | 0.952 |
| `drill_sergeant` | LISTEN UP! TARGET IS BETWEEN 26 AND 49. GUESS 37. MOVE! | 1.000 | 4.38 | 2 | 0.857 |

**Measurable differences from baseline:**
- `drill_sergeant` caps ratio **1.00 vs 0.03** (37× louder) and shares only
  ~14% of baseline's vocabulary (divergence 0.86).
- `analyst` uses **7.0 vs 4.4** characters per word (denser, numeric) and
  shares only ~5% of baseline vocabulary (divergence 0.95).
- `encourager` adds **2 exclamations vs 0** and diverges 0.77.

These metrics are asserted in `tests/test_personas.py`, so the specialization
is regression-protected, not just a one-off screenshot.

---

## RAG: before/after retrieval

The coach augments its tip with a passage retrieved from the `knowledge/`
corpus (three sources, TF-IDF ranked), citing the source document.

**Before (rule-only tip, Hard mode opening):**
```
I'm fairly confident: the number is between 1 and 100. Try 50 to cut the
remaining range roughly in half.
```

**After (same tip + retrieved passage from `difficulty_notes.md`):**
```
Hard mode uses the range 1 to 100 with only 5 attempts allowed. This is
tight: perfect binary search needs 7 guesses to guarantee covering 100
numbers, so every guess must bisect the range precisely.
```
**Impact:** retrieval converts a generic midpoint hint into situation-specific
coaching grounded in a **cited** source — here warning the player that Hard
mode has no margin for a wasted turn.

---

## Reliability & guardrails
- **Input validation:** malformed history entries and non-numeric guesses are
  logged and skipped rather than crashing.
- **Contradiction guardrail:** impossible feedback collapses the range; the
  coach detects this, resets to the full range, and reports confidence 0.0.
- **No-secret guarantee:** the secret is never a parameter, enforced by
  `test_coach_signature_has_no_secret_parameter`.
- **Evaluation:** `eval_hint_coach.py` solves 100% of possible games within
  the binary-search bound; 77 pytest tests cover all components.

## Limitations & future work
- Rule-based tips have limited natural-language variety (the deliberate
  trade-off for reproducibility). A future hybrid could optionally call an LLM
  to paraphrase while keeping the deterministic core as the source of truth.
- The retriever uses lexical TF-IDF; it would miss paraphrased queries that
  share no vocabulary with the corpus. Semantic embeddings would improve
  recall at the cost of a dependency.
- The opening-move tip currently reads as "fairly confident" despite having no
  feedback yet — a known wording limitation documented in `human_eval.md`.
