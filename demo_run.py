"""End-to-end demonstration driver — produces the execution evidence.

Runs the full system (coach + RAG retriever + planning agent + personas) on
concrete inputs and prints clearly labeled outputs for each case:

    1. End-to-end games   — the agent plays real games to completion.
    2. AI feature behavior — RAG retrieval and the agent's reasoning trace.
    3. Guardrails / eval   — contradiction reset, malformed input, no-secret.

Reproduce the README's "Execution Evidence" section with:

    python3 demo_run.py

Output is deterministic (no randomness, no network), so it matches the README.
"""

from __future__ import annotations

import logging

from agent import run_agent
from hint_coach import suggest_next_guess
from personas import apply_persona, divergence_from_baseline, style_metrics
from retriever import Retriever

# Keep the demo transcript clean; guardrail logs are shown deliberately below.
logging.disable(logging.CRITICAL)

RETRIEVER = Retriever()


def rule(title: str) -> None:
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


def play_game(difficulty: str, low: int, high: int, secret: int) -> None:
    """Agent plays a full game against a fixed secret, following its own advice."""
    print(f"\n--- Game: {difficulty} mode, range {low}-{high}, secret={secret} ---")
    history = []
    for turn in range(1, 12):
        res = run_agent(low, high, history, retriever=RETRIEVER, difficulty=difficulty)
        guess = res.guess
        print(f"Turn {turn}: INPUT guess={guess:<3} "
              f"| coach conf={res.confidence:.0%} decision={res.decision}")
        if guess == secret:
            print(f"         OUTCOME: Win  -> coach tip: {res.tip}")
            print(f"         Solved in {turn} guesses.")
            return
        outcome = "Too High" if guess > secret else "Too Low"
        print(f"         OUTCOME: {outcome:<8} -> coach tip: {res.tip}")
        history.append((guess, outcome))


def main() -> None:
    # ------------------------------------------------------------------ #
    rule("1. END-TO-END SYSTEM RUN (agent plays real games to completion)")
    play_game("Normal", 1, 50, secret=37)
    play_game("Hard", 1, 100, secret=8)

    # ------------------------------------------------------------------ #
    rule("2. AI FEATURE BEHAVIOR")

    print("\n[RAG] Retrieval grounds the tip in a cited knowledge-base source.")
    print("Input: Hard mode, opening move (no history)")
    hint = suggest_next_guess(1, 100, [], retriever=RETRIEVER, difficulty="Hard")
    print(f"  BEFORE (rule-only tip): {hint.tip}")
    print(f"  AFTER  (retrieved from {hint.retrieved_source}):")
    print(f"    {hint.retrieved_note.splitlines()[0]} ...")
    print(f"  Sources indexed: {hint.sources}")

    print("\n[Persona] Same recommendation, four measurably different tones.")
    base = apply_persona(hint, "baseline")
    for persona in ("baseline", "encourager", "analyst", "drill_sergeant"):
        text = apply_persona(hint, persona)
        m = style_metrics(text)
        div = divergence_from_baseline(text, base)
        print(f"  {persona:<14} caps={m['caps_ratio']:.2f} "
              f"avg_word_len={m['avg_word_len']:.1f} divergence={div}")
        print(f"                 -> {text}")

    print("\n[Agent] Five-step reasoning chain for one decision.")
    res = run_agent(1, 100, [(50, "Too High"), (25, "Too Low")],
                    retriever=RETRIEVER, difficulty="Hard", persona="analyst")
    for s in res.trace:
        print(f"  Step {s.step} [{s.tool}] -> {s.observation}")

    # ------------------------------------------------------------------ #
    rule("3. RELIABILITY / GUARDRAIL BEHAVIOR")

    print("\n[Guardrail] Contradictory feedback -> safe reset, confidence 0.")
    r1 = suggest_next_guess(1, 100, [(60, "Too Low"), (40, "Too High")])
    print(f"  Input: history=[(60,'Too Low'),(40,'Too High')]  (impossible)")
    print(f"  Output: suggestion={r1.suggestion} confidence={r1.confidence} "
          f"strategy={r1.strategy!r}")
    print(f"          tip: {r1.tip}")

    print("\n[Guardrail] Malformed history entry -> skipped, not crashed.")
    r2 = suggest_next_guess(1, 100, [(50, "Too High"), "junk", ("x", "Too Low")])
    print(f"  Input: history=[(50,'Too High'),'junk',('x','Too Low')]")
    print(f"  Output: suggestion={r2.suggestion} range=[{r2.low},{r2.high}] "
          f"(only the valid entry applied)")

    print("\n[Guardrail] Coach never receives the secret -> cannot leak it.")
    import inspect
    params = list(inspect.signature(suggest_next_guess).parameters)
    print(f"  suggest_next_guess params: {params}")
    print(f"  'secret' in params: {'secret' in params}")


if __name__ == "__main__":
    main()
