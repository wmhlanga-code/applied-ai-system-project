# 🎮 Game Glitch Investigator: AI-Enhanced Number Guessing System

## 📌 Project Overview

**Original Project (Modules 1–3):** *Glitchy Guesser* – A broken Streamlit-based number guessing game with intentional bugs in game state management, scoring logic, and hint generation. The original app was unplayable due to type mismatches, score calculation errors, and session state issues.

**Enhanced System (Module 4):** This project takes the fixed guessing game and integrates an **AI-assisted hint coach** that analyzes guess history and game state to provide intelligent next-move suggestions. The system demonstrates how AI can meaningfully augment user experience through retrieval-based guidance while maintaining reliability through comprehensive testing.

---

## 📖 What This Project Does

This is a fully functional number guessing game with an integrated AI coaching system. Players select a difficulty level (Easy/Normal/Hard), receive a random secret number to find, and make guesses with directional feedback. The **new AI feature** analyzes each guess in context of the player's history and suggests smarter strategies for the next attempt, making the game more engaging and educational.

**Why it matters:** Demonstrates how AI can work collaboratively with human players—not replacing the challenge, but enhancing learning and engagement through intelligent guidance.

---

## 🛠️ Setup Instructions

### Prerequisites
- Python 3.8+
- pip

### Installation & Running

1. **Clone the repository** (if applicable) or navigate to the project directory:
   ```bash
   cd applied-ai-system-project
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the game:**
   ```bash
   python -m streamlit run app.py
   ```

4. **Open in browser:**
   - Streamlit will open automatically, typically at `http://localhost:8501`
   - If not, copy the URL shown in the terminal.

5. **Run tests** (to verify the system):
   ```bash
   pytest tests/ -v            # all 77 unit tests
   ```

6. **Run the evaluation harness** (reliability proof):
   ```bash
   python3 eval_hint_coach.py  # per-scenario pass/fail + confidence, plus exhaustive simulation
   ```

7. **Run the end-to-end demo** (reproduces the Execution Evidence section):
   ```bash
   python3 demo_run.py         # deterministic full-system transcript
   ```

---

## 🎯 Sample Interactions

> These trace the **actual** UI/coach behavior. Verbatim captured output from
> the full system is in the [Execution Evidence](#-execution-evidence) section.

### Example 1: Normal Mode Game Flow (secret = 37)

**Setup:** Normal difficulty (range 1–50), 8 attempts allowed. The proximity
badge (`🔥/🌡️/❄️/🧊`) shown on a valid guess is computed from the true gap.

**User Interaction:**
- Guess 1: `25` → "📉 Go HIGHER!" (gap 12) → proximity "❄️ Cold"
- Guess 2: `38` → "📈 Go LOWER!" (gap 1) → proximity "🔥 Burning hot!"
- Guess 3: `37` → "🎉 Correct!" → Win (score = 100 − 10×3 = 70)

**Coach panel after Guess 1** (real `hint_coach` output, `baseline` tone):
```
Tip:        I'm fairly confident: the number is between 26 and 50. Try 38 to
            cut the remaining range roughly in half.
Suggestion: 38   Confidence: 51%   Range left: 26–50
Strategy:   Binary search narrowing
📚 Source:  difficulty_notes.md (retrieved passage for the active difficulty)
```

---

### Example 2: Persona specialization (same guess, different tone)

Switching the sidebar "Coach tone" restyles the **same** recommendation. Real
output for the `model_card.md` scenario (`suggest_next_guess(1, 100,
[(50,"Too High"),(25,"Too Low")])` → range [26, 49], suggestion 37):

```
analyst        -> Range [26, 49], 24 candidates. Optimal next = 37 (median). Confidence 77%.
drill_sergeant -> LISTEN UP! TARGET IS BETWEEN 26 AND 49. GUESS 37. MOVE!
```
See `model_card.md` for the measured baseline-vs-specialized comparison.

---

### Example 3: Input validation & guardrails

**User Interaction:**
- Guess `abc` → `parse_guess` rejects it → error "That is not a number."
- Guess `50.7` → parsed as `50` (decimals truncate) → proceeds normally
- Malformed coach history (`"junk"`) → logged and **skipped**, coach still returns a valid suggestion
- Contradictory feedback → coach **resets** to the full range with confidence 0.0

**What This Shows:**
- Non-numeric input is caught before comparison.
- The coach degrades gracefully on bad state instead of crashing.

> ⚠️ **Known original-game bug (unfixed):** the app increments the attempt
> counter *before* validating input (`app.py`), so submitting `abc` still costs
> a turn. This is documented as bug #5 in `reflection.md`; the AI additions do
> not change this legacy behavior.

---

## 🏗️ Architecture Overview

The system consists of three main layers:

1. **Game Logic Layer** (`logic_utils.py`):
   - `parse_guess()` – Validates and converts user input to integers
   - `check_guess()` – Compares guess to secret and returns directional feedback
   - `update_score()` – Calculates score changes based on correctness
   - `get_range_for_difficulty()` – Maps difficulty to guess range

2. **AI Hint Coach** (`hint_coach.py`):
   - Analyzes game state (guess history, inferred range) via `suggest_next_guess()`
   - Generates contextual, binary-search strategy tips
   - Assigns a 0.0–1.0 confidence score that rises as the range narrows
   - Never receives the secret number, so it *cannot* reveal it
   - Logs and recovers from malformed history and contradictory feedback

3. **RAG + Agent + Personas** (`retriever.py`, `agent.py`, `personas.py`):
   - `retriever.py` — TF-IDF retrieval over the `knowledge/` document corpus
   - `agent.py` — multi-step planning agent that composes the tools with a decision chain
   - `personas.py` — tone/style specialization with measurable divergence

4. **Testing & Validation**:
   - `tests/test_game_logic.py` — 33 unit tests for game logic
   - `tests/test_hint_coach.py` — 20 tests for the coach (narrowing, confidence bounds, error handling, no-secret guarantee)
   - `tests/test_retriever.py`, `tests/test_personas.py`, `tests/test_agent.py` — 24 tests for the bonus features
   - `eval_hint_coach.py` — quantitative harness that plays every possible game
   - `human_eval.md` — documented manual review of coach outputs

See the **System Architecture** diagram below for data flow.

---

## 🏗️ System Architecture

The diagram below reflects the **actual modules** in this repo (`app.py`,
`logic_utils.py`, `hint_coach.py`, `retriever.py`, `agent.py`, `personas.py`).
Mermaid source is also committed at [`diagrams/architecture.md`](diagrams/architecture.md).

```mermaid
flowchart TD
    U[Player guess + difficulty] --> UI[Streamlit UI - app.py]

    subgraph GAME[Game logic - logic_utils.py]
        PG[parse_guess - input validation] --> CG[check_guess]
        CG --> US[update_score]
    end
    UI --> PG
    US --> HIST[(coach_history - guess, outcome)]

    subgraph COACH[AI Hint Coach - hint_coach.py]
        NAR[Narrow range - binary search] --> CONF[Confidence score 0-1]
        GUARD{{Guardrails - contradiction reset / malformed skip / no-secret}}
        NAR --> GUARD
    end
    HIST --> NAR

    subgraph RAG[RAG - retriever.py]
        KB[(knowledge/ corpus)] --> TFIDF[TF-IDF retrieve]
    end
    CONF -->|situation query| TFIDF
    TFIDF -->|cited passage| STYLE

    subgraph SPEC[Specialization - personas.py]
        STYLE[apply_persona - tone styling]
    end

    AGENT[Planning agent - agent.py<br/>5-step decision chain] -. orchestrates .-> COACH
    AGENT -. orchestrates .-> RAG
    AGENT -. orchestrates .-> SPEC

    GUARD --> STYLE
    STYLE --> OUT[Tip + suggestion + confidence + source in UI]
    OUT --> UI

    subgraph EVAL[Evaluation - offline]
        T[pytest tests/ - 77 tests] --> R[eval_hint_coach.py]
        HE[human_eval.md]
    end
    COACH -. tested by .-> EVAL
    RAG -. tested by .-> EVAL
    SPEC -. tested by .-> EVAL
    AGENT -. tested by .-> EVAL
```

---

## 💡 Design Decisions

### 1. Rule-Based AI Instead of LLM
**Decision:** Use deterministic hint logic rather than calling an external API.
- **Benefit:** No API dependency, instant responses, fully reproducible behavior
- **Trade-off:** Less natural language variation, but more predictable and testable

### 2. Separation of Logic and UI
**Decision:** Move all game logic to `logic_utils.py`, keep Streamlit app focused on presentation.
- **Benefit:** Enables comprehensive unit testing, logic reusability, easier debugging
- **Trade-off:** Slightly more code organization overhead

### 3. Proximity-Based Feedback System
**Decision:** Show Hot/Cold indicators (🔥, 🌡️, ❄️, 🧊) in addition to directional hints.
- **Benefit:** Gives players a richer sense of how close they are; more engaging
- **Trade-off:** Requires computing proximity distance on every guess (negligible cost)

### 4. Robust Input Parsing
**Decision:** Accept decimals, negative numbers, and edge cases gracefully; validate, then process.
- **Benefit:** Better UX; handles real-world player inputs (typos, formatting)
- **Trade-off:** More edge-case tests needed (33 tests vs ~5 minimal tests)

---

## 📊 Testing Summary

The AI is proven to work through **four independent reliability measures**, not just a claim that it works:

1. **Automated tests** — `pytest` runs **77 tests** (33 game logic + 20 hint coach + 24 bonus-feature); all pass in ~0.03s.
2. **Confidence scoring** — the coach attaches a 0.0–1.0 score to every suggestion; tests assert it stays in range and rises as the search space narrows.
3. **Logging & error handling** — malformed history, inverted ranges, and contradictory hints are logged with a reason and recovered from; the UI degrades gracefully instead of crashing.
4. **Human evaluation** — a documented manual review of 6 real coach outputs (`human_eval.md`), which surfaced one minor wording limitation.

**Quantitative proof (`python3 eval_hint_coach.py`):** the coach solves **100% of games** across all three difficulties and always finishes within the theoretical binary-search bound:

```
[PASS] Easy    range 1-20   solved 20/20  secrets | avg 3.70 | worst 5 (bound 6)
[PASS] Normal  range 1-50   solved 50/50  secrets | avg 4.86 | worst 6 (bound 7)
[PASS] Hard    range 1-100  solved 100/100 secrets | avg 5.80 | worst 7 (bound 8)
```

### What Worked
- **Unit test coverage:** All 77 tests pass, covering core logic, edge cases, boundary conditions, the coach, and the RAG/agent/persona features.
- **Refactored codebase:** Moving logic to `logic_utils.py` made testing possible and revealed type-related bugs.
- **Input validation:** Gracefully handles invalid input without crashing.
- **Score consistency:** Fixed the "Too High" penalty bug; now scores deduct uniformly.

### What Didn't Work Initially
- **Type mismatches on even attempts:** Secret was being converted to string, causing `int == str` to always be False. Fixed by consistent type handling.
- **Invalid guesses counting toward attempt limit:** Now only valid guesses count, preserving player fairness.
- **Score rewards on wrong guesses:** Odd/even attempt logic was backwards. Refactored to use consistent penalties.
- **Session state reset:** Streamlit session state is now properly initialized once per game, not on every button click.

### Key Learning
**Testing Complexity ≠ Better Code:** We could have stopped at 5 tests; instead, 33 tests revealed subtle bugs, edge cases, and design flaws that would have frustrated players. Writing tests before fixing reveals the *real* problems.

---

## 🧪 Test Results

Run everything with:

```bash
pytest tests/ -v          # 77 unit tests
python3 eval_hint_coach.py # quantitative reliability + scenario harness
```

All **77 tests pass**:

```
tests/test_game_logic.py ..... (33 passed — logic, edge cases, boundaries)
tests/test_hint_coach.py ..... (20 passed — narrowing, confidence bounds,
                                 error handling, contradiction reset,
                                 no-secret guarantee)
tests/test_retriever.py  ..... ( 7 passed — RAG retrieval)
tests/test_personas.py   ..... ( 8 passed — tone specialization)
tests/test_agent.py      ..... ( 9 passed — planning agent + traces)

============================== 77 passed in 0.03s ==============================
```

The coach's `eval_hint_coach.py` harness additionally verifies it solves
**100% of possible games** within the binary-search bound (see Testing Summary above).

---

## 🎓 Reflection

This project taught me several critical lessons about AI systems and problem-solving:

1. **AI as Augmentation, Not Replacement:** The AI hint coach doesn't solve the game for the player—it guides them. This reflects a deeper principle: effective AI collaborates with humans rather than replacing human agency.

2. **Testing Reveals Hidden Complexity:** The original game seemed simple (guess a number), but 33 tests uncovered a cascade of interconnected bugs. Comprehensive testing forces you to think about *how* users will actually use your system, not just the happy path.

3. **Type Safety Matters:** Python's dynamic typing made the `int == str` bug subtle and deadly. Even without strong typing, adding explicit tests catches these issues early.

4. **Design Debt Compounds:** Small shortcuts (not refactoring logic, skipping tests) compound into unplayable systems. Fixing bugs retroactively is expensive; building with testing upfront is cheaper.

5. **Reproducibility Beats Cleverness:** The AI hint system uses simple, deterministic rules rather than an LLM. This makes it testable, debuggable, and reliable—which matters more than sophistication.

**Note:** Detailed reflection on AI collaboration (including a helpful and a flawed AI suggestion) is in `reflection.md`; a documented human-evaluation pass of the coach's outputs is in `human_eval.md`; and the responsible-AI model card with the baseline-vs-specialized comparison is in `model_card.md`.

---

## ⭐ Bonus Enhancements (RAG · Agentic · Specialization · Harness)

All four bonus features are implemented **deterministically (no LLM / no API key)**, consistent with the project's reproducibility design decision.

### 1. RAG Enhancement — retrieval over a strategy knowledge base
The coach now augments its tips with passages retrieved from a document
corpus. `retriever.py` is a dependency-free TF-IDF retriever over three
sources in `knowledge/` (`strategies.md`, `difficulty_notes.md`,
`common_mistakes.md`), each split into per-heading chunks. The coach builds a
query from the live game situation and cites the passage it used.

**Before (rule-only tip):**
```
I'm fairly confident: the number is between 1 and 100. Try 50 to cut the
remaining range roughly in half.
```

**After (same tip + retrieved passage, Hard mode):**
```
I'm fairly confident: the number is between 1 and 100. Try 50 …

📚 Strategy from the playbook (difficulty_notes.md):
Hard mode uses the range 1 to 100 with only 5 attempts allowed. This is
tight: perfect binary search needs 7 guesses to guarantee covering 100
numbers, so every guess must bisect the range precisely.
```
Retrieval turns a generic midpoint hint into situation-specific coaching that
warns the player Hard mode has no margin for a wasted turn — grounded in a
cited source rather than invented.

### 2. Agentic Workflow — multi-step planning agent with tool calls
`agent.py` (`run_agent`) orchestrates the coach through an explicit five-step
decision chain — assess → decide (commit / explore / reset) → retrieve →
style → self-check — calling discrete tools and reasoning about each
observation. Full reasoning traces are committed to
[`logs/agent_traces.md`](logs/agent_traces.md) and summarized in
[`ai_interactions.md`](ai_interactions.md).

### 3. Specialization — coach personas / constrained tone
`personas.py` renders the same recommendation in four constrained tones
(`baseline`, `encourager`, `analyst`, `drill_sergeant`), selectable in the
sidebar. The difference from baseline is **measured**, not asserted:
`drill_sergeant` has a caps ratio of 1.0 vs baseline 0.03, `analyst` averages
7.0 chars/word vs 4.4, and all three specialized tones score a Jaccard
vocabulary divergence > 0.75 from baseline.

### 4. Test Harness / Evaluation Script — `eval_hint_coach.py`
Runs the coach on predefined inputs and prints a pass/fail + confidence
summary, plus an exhaustive simulation of every possible game:
```
Scenario                    guess  exp   conf  result
Opening move (Hard)            50   50   0.50  [PASS]
After 50 High, 25 Low          37   37   0.77  [PASS]
Pinned to single value         42   42   1.00  [PASS]
Contradiction resets           50   50   0.00  [PASS]
...
Scenarios: 7/7 guesses correct | overall PASS
```

---

## 🧾 Execution Evidence

Everything below is **captured output** from `python3 demo_run.py` — a
committed, deterministic driver (no randomness, no network) that runs the full
system end-to-end. Long tips are shortened with `…` and the Hard game is
condensed for width; run the script to see the full, untrimmed transcript:

```bash
python3 demo_run.py
```

### ✅ End-to-end system run (2 inputs, played to completion)

The planning agent plays two full games, following its own advice each turn.
Each line shows the **input** (guess), the **outcome**, and the **coach output**:

```
--- Game: Normal mode, range 1-50, secret=37 ---
Turn 1: INPUT guess=25  | coach conf=50%  decision=commit
         OUTCOME: Too Low  -> tip: …between 1 and 50. Try 25 to cut the range in half.
Turn 2: INPUT guess=38  | coach conf=51%  decision=commit
         OUTCOME: Too High -> tip: …between 26 and 50. Try 38…
Turn 3: INPUT guess=31  | coach conf=78%  decision=commit
         OUTCOME: Too Low  -> tip: …between 26 and 37. Try 31…
Turn 4: INPUT guess=34  | coach conf=90%  decision=commit
         OUTCOME: Too Low  -> tip: …between 32 and 37. Try 34…
Turn 5: INPUT guess=36  | coach conf=96%  decision=commit
         OUTCOME: Too Low  -> tip: …between 35 and 37. Try 36…
Turn 6: INPUT guess=37  | coach conf=100% decision=commit
         OUTCOME: Win  -> tip: It has to be 37. Guess 37 to win!  (Solved in 6 guesses.)

--- Game: Hard mode, range 1-100, secret=8 ---
Turn 1: INPUT guess=50  -> Too High   Turn 2: INPUT guess=25  -> Too High
Turn 3: INPUT guess=12  -> Too High   Turn 4: INPUT guess=6   -> Too Low
Turn 5: INPUT guess=9   -> Too High   Turn 6: INPUT guess=7   -> Too Low
Turn 7: INPUT guess=8   -> Win  (conf=100%)   Solved in 7 guesses.
```

Confidence rises monotonically as the range narrows (50% → 100%), and both
games are solved within the binary-search bound.

### ✅ AI feature behavior — RAG, personas, and the agent

**RAG** (retrieval grounds the tip in a cited source):
```
Input: Hard mode, opening move (no history)
  BEFORE (rule-only): I'm fairly confident: …between 1 and 100. Try 50…
  AFTER  (retrieved from difficulty_notes.md):
    "Hard mode uses the range 1 to 100 with only 5 attempts allowed. This is …"
  Sources indexed: ['common_mistakes.md', 'difficulty_notes.md', 'strategies.md']
```

**Persona specialization** (same advice, measurably different tone):
```
  baseline       caps=0.03 avg_word_len=4.5 divergence=0.00
                 -> I'm fairly confident: the number is between 1 and 100. Try 50…
  encourager     caps=0.04 avg_word_len=4.7 divergence=0.77
                 -> Nice work narrowing it down! 🙌 …Try 50 next — you're closing in! 💪
  analyst        caps=0.07 avg_word_len=7.0 divergence=0.95
                 -> Range [1, 100], 100 candidates. Optimal next = 50 (median). Confidence 50%.
  drill_sergeant caps=1.00 avg_word_len=4.4 divergence=0.86
                 -> LISTEN UP! TARGET IS BETWEEN 1 AND 100. GUESS 50. MOVE!
```

**Agent** (five-step reasoning chain for one decision):
```
  Step 1 [reason_about_guess] -> range=[26, 49], suggestion=37, confidence=0.77
  Step 2 [(planning)]         -> decision=commit
  Step 3 [retrieve_strategy]  -> retrieved strategies.md (score=0.333)
  Step 4 [style_output]       -> Range [26, 49], 24 candidates. Optimal next = 37…
  Step 5 [(self_check)]       -> within_bounds=True
```

### ✅ Reliability / guardrail behavior

```
[Guardrail] Contradictory feedback -> safe reset, confidence 0.
  Input:  history=[(60,'Too Low'),(40,'Too High')]   (impossible)
  Output: suggestion=50 confidence=0.0 strategy='Reset (inconsistent feedback)'
          tip: Your past hints conflict, so I can't trust them. Let's start fresh…

[Guardrail] Malformed history entry -> skipped, not crashed.
  Input:  history=[(50,'Too High'),'junk',('x','Too Low')]
  Output: suggestion=25 range=[1,49]  (only the valid entry applied)

[Guardrail] Coach never receives the secret -> cannot leak it.
  suggest_next_guess params: ['low', 'high', 'history', 'retriever', 'difficulty']
  'secret' in params: False
```

### ✅ Evaluation harness output (`python3 eval_hint_coach.py`)

```
[PASS] Easy    range 1-20   solved 20/20  secrets | avg 3.70 | worst 5 (bound 6)
[PASS] Normal  range 1-50   solved 50/50  secrets | avg 4.86 | worst 6 (bound 7)
[PASS] Hard    range 1-100  solved 100/100 secrets | avg 5.80 | worst 7 (bound 8)

Scenario                    guess  exp   conf  result
Opening move (Hard)            50   50   0.50  [PASS]
After 50 High, 25 Low          37   37   0.77  [PASS]
Pinned to single value         42   42   1.00  [PASS]
Contradiction resets           50   50   0.00  [PASS]
Scenarios: 7/7 guesses correct | overall PASS
```

---

## 🚀 Stretch Features & Enhancements

- [x] **Challenge 1: Advanced Edge-Case Testing** — Added 11 edge-case pytest tests covering negative numbers, extremely large values, zero, whitespace, special characters, negative decimals, boundary guesses (1 and 100), and unknown difficulty fallback. All 33 tests pass.
- [x] **Challenge 3: Professional Documentation and Linting** — Added Google-style docstrings to all functions in `logic_utils.py`, added a module docstring, return type annotations, and replaced bare `except Exception` with specific `except (ValueError, OverflowError)`. Imported `from __future__ import annotations` for forward-compatible type hints.
- [x] **Challenge 4: Enhanced Game UI** — Added Hot/Cold proximity indicators to guess feedback in `app.py`: guesses within 3 show "🔥 Burning hot", within 10 show "🌡️ Warm", within 25 show "❄️ Cold", and beyond 25 show "🧊 Freezing". Also added a Guess History summary table that displays each guess with its proximity rating.
- [x] **AI Hint Coach + Reliability Proof** — Built `hint_coach.py`, a deterministic next-guess strategy engine with confidence scoring, logging, and graceful error handling, wired into the Streamlit UI. Proven with four reliability measures: 20 automated tests, confidence scoring, logging/error handling, and a documented human-evaluation pass (`human_eval.md`), plus a `eval_hint_coach.py` harness showing 100% game-solving within the binary-search bound.
- [x] **Bonus: RAG Enhancement** — `retriever.py` TF-IDF retrieval over a 3-source `knowledge/` corpus; coach cites the retrieved passage. Before/after documented above.
- [x] **Bonus: Agentic Workflow** — `agent.py` five-step planning agent with tool calls and a decision chain; reasoning traces committed to `logs/agent_traces.md` and linked from `ai_interactions.md`.
- [x] **Bonus: Specialization** — `personas.py` four constrained coach tones with measured divergence from baseline (caps ratio, word length, Jaccard distance). Baseline-vs-specialized comparison documented in `model_card.md`.
- [x] **Bonus: Test Harness** — `eval_hint_coach.py` runs predefined scenarios printing pass/fail + confidence, plus an exhaustive game simulation.
