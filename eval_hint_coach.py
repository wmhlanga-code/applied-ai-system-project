"""Quantitative reliability harness for the AI Hint Coach.

Runs the coach against every possible secret in each difficulty range,
always playing its own recommended guess, and reports how many guesses it
needs. This turns "the coach seems smart" into a measurable claim:

    * It should *always* solve the game (100% success).
    * It should do so in at most ceil(log2(range)) + 1 guesses.

Run directly:

    python3 eval_hint_coach.py
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import List, Optional, Tuple

from hint_coach import suggest_next_guess

# (label, low, high) for each difficulty the game ships with.
RANGES = [
    ("Easy", 1, 20),
    ("Normal", 1, 50),
    ("Hard", 1, 100),
]


def play_one_game(low: int, high: int, secret: int, max_guesses: int = 20):
    """Let the coach solve a single game. Returns the number of guesses used.

    Raises AssertionError if the coach fails to converge, which is exactly
    the kind of reliability regression we want a failing signal for.
    """
    history = []
    for turn in range(1, max_guesses + 1):
        result = suggest_next_guess(low, high, history)
        guess = result.suggestion
        if guess == secret:
            return turn
        outcome = "Too High" if guess > secret else "Too Low"
        history.append((guess, outcome))
    raise AssertionError(
        f"Coach failed to find secret={secret} in range [{low}, {high}] "
        f"within {max_guesses} guesses"
    )


def evaluate() -> bool:
    """Evaluate every difficulty. Returns True if all bounds hold."""
    all_ok = True
    print("AI Hint Coach — reliability evaluation")
    print("=" * 52)
    for label, low, high in RANGES:
        span = high - low + 1
        theoretical_max = math.ceil(math.log2(span)) + 1
        guess_counts = [
            play_one_game(low, high, secret) for secret in range(low, high + 1)
        ]
        worst = max(guess_counts)
        avg = sum(guess_counts) / len(guess_counts)
        ok = worst <= theoretical_max
        all_ok = all_ok and ok
        status = "PASS" if ok else "FAIL"
        print(
            f"[{status}] {label:<7} range {low}-{high:<4} "
            f"solved {len(guess_counts)}/{len(guess_counts)} secrets | "
            f"avg {avg:4.2f} | worst {worst} (bound {theoretical_max})"
        )
    print("=" * 52)
    print("RESULT:", "all difficulties within bounds" if all_ok else "REGRESSION")
    return all_ok


# ---------------------------------------------------------------------------
# Scenario harness: predefined inputs -> expected outputs, printed pass/fail.
# ---------------------------------------------------------------------------


@dataclass
class Scenario:
    """One predefined input with its expected suggestion and confidence floor."""

    name: str
    low: int
    high: int
    history: list
    expect_suggestion: int
    min_confidence: float
    max_confidence: float = 1.0


SCENARIOS: List[Scenario] = [
    Scenario("Opening move (Hard)", 1, 100, [], 50, 0.5, 0.5),
    Scenario("After 50 Too High", 1, 100, [(50, "Too High")], 25, 0.4, 0.6),
    Scenario("After 50 High, 25 Low", 1, 100, [(50, "Too High"), (25, "Too Low")], 37, 0.7, 0.85),
    Scenario("Pinned to single value", 1, 100, [(41, "Too Low"), (43, "Too High")], 42, 0.9, 1.0),
    Scenario("Too Low narrows up", 1, 100, [(50, "Too Low")], 75, 0.4, 0.6),
    Scenario("Contradiction resets", 1, 100, [(60, "Too Low"), (40, "Too High")], 50, 0.0, 0.0),
    Scenario("Malformed entry skipped", 1, 100, [(50, "Too High"), "junk"], 25, 0.4, 0.6),
]


def run_scenarios() -> bool:
    """Run each predefined scenario and print a pass/fail + confidence table."""
    print("\nAI Hint Coach — scenario harness")
    print("=" * 74)
    print(f"{'Scenario':<26} {'guess':>6} {'exp':>4} {'conf':>6}  result")
    print("-" * 74)
    all_ok = True
    guesses_correct = 0
    for sc in SCENARIOS:
        result = suggest_next_guess(sc.low, sc.high, sc.history)
        guess_ok = result.suggestion == sc.expect_suggestion
        conf_ok = sc.min_confidence <= result.confidence <= sc.max_confidence
        ok = guess_ok and conf_ok
        all_ok = all_ok and ok
        guesses_correct += int(guess_ok)
        status = "PASS" if ok else "FAIL"
        flags = ""
        if not guess_ok:
            flags += f" guess!={sc.expect_suggestion}"
        if not conf_ok:
            flags += f" conf∉[{sc.min_confidence},{sc.max_confidence}]"
        print(
            f"{sc.name:<26} {result.suggestion:>6} {sc.expect_suggestion:>4} "
            f"{result.confidence:>6.2f}  [{status}]{flags}"
        )
    print("=" * 74)
    print(f"Scenarios: {guesses_correct}/{len(SCENARIOS)} guesses correct | "
          f"overall {'PASS' if all_ok else 'FAIL'}")
    return all_ok


if __name__ == "__main__":
    import sys

    ok_exhaustive = evaluate()
    ok_scenarios = run_scenarios()
    sys.exit(0 if (ok_exhaustive and ok_scenarios) else 1)
