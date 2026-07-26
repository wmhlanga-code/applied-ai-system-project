"""Deterministic AI Hint Coach for the Glitchy Guesser game.

The coach analyzes the player's guess history and the active range, then
recommends a smart next guess along with a confidence score and a
human-readable tip.

Reliability properties this module is designed around:

* **No secret leakage** — ``suggest_next_guess`` never receives the secret
  number. It reasons purely from the directional feedback ("Too High" /
  "Too Low") the player already saw, so it *cannot* reveal the answer.
* **Confidence scoring** — every suggestion carries a 0.0-1.0 score that
  rises as the search space narrows.
* **Logging & error handling** — malformed history, inverted ranges, and
  contradictory feedback are logged and handled gracefully rather than
  crashing the game.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

logger = logging.getLogger("hint_coach")

# The set of outcomes the coach knows how to reason about. Anything else in
# the history is logged and skipped rather than trusted blindly.
VALID_OUTCOMES = {"Too High", "Too Low", "Win"}


@dataclass
class HintResult:
    """A single recommendation from the coach.

    Attributes:
        suggestion: The recommended next guess.
        low: Inferred lower bound of where the secret can still be (inclusive).
        high: Inferred upper bound of where the secret can still be (inclusive).
        confidence: How sure the coach is, from 0.0 (no idea) to 1.0 (certain).
        tip: A human-readable sentence the UI can show the player.
        strategy: Short label describing the reasoning used.
        retrieved_note: A relevant snippet pulled from the knowledge base
            (RAG), or empty string when no retriever was supplied.
        retrieved_source: The knowledge-base document the note came from.
        sources: All knowledge-base sources consulted for this hint.
    """

    suggestion: int
    low: int
    high: int
    confidence: float
    tip: str
    strategy: str
    retrieved_note: str = ""
    retrieved_source: str = ""
    sources: List[str] = field(default_factory=list)


def _coerce_int(value) -> Optional[int]:
    """Best-effort conversion to int, returning None on failure."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _build_tip(low: int, high: int, suggestion: int, confidence: float) -> str:
    """Compose a friendly, secret-safe tip for the player."""
    span = high - low
    if span <= 0:
        return f"It has to be {low}. Guess {low} to win!"

    if confidence >= 0.75:
        opener = "I'm very confident"
    elif confidence >= 0.4:
        opener = "I'm fairly confident"
    else:
        opener = "Early days"

    return (
        f"{opener}: the number is between {low} and {high}. "
        f"Try {suggestion} to cut the remaining range roughly in half."
    )


def _retrieve(retriever, query: str) -> Tuple[str, str, List[str]]:
    """Run retrieval defensively; never let a RAG failure break the coach.

    Returns:
        (note, source, sources). All empty/blank if retrieval is unavailable
        or fails.
    """
    if retriever is None:
        return "", "", []
    try:
        hits = retriever.retrieve(query, top_k=1)
        sources = list(getattr(retriever, "sources", []))
        if not hits:
            return "", "", sources
        top = hits[0]
        # Prose only (drop the heading line) for a clean UI note.
        body = top.text.split("\n", 1)[-1].strip() if "\n" in top.text else top.text
        return body, top.source, sources
    except Exception as exc:  # noqa: BLE001 - retrieval is best-effort
        logger.warning("Retrieval failed for query %r: %s", query, exc)
        return "", "", []


def describe_situation(
    low: int, high: int, initial_span: int, applied: int, difficulty: str = ""
) -> str:
    """Build a natural-language query describing the current game state.

    Used as the retrieval query for the RAG knowledge base.
    """
    span = high - low
    if applied == 0:
        phase = "opening move first guess wide range aim middle"
    elif span <= 0:
        phase = "endgame only one candidate left guess it"
    elif span <= 3:
        phase = "endgame narrow range few candidates panic guessing"
    elif span <= initial_span // 2:
        phase = "midgame narrowing keep bisecting discipline"
    else:
        phase = "binary search narrowing throw away half range"
    parts = [phase, f"range {low} to {high}"]
    if difficulty:
        parts.append(f"{difficulty} mode")
    return " ".join(parts)


def suggest_next_guess(
    low: int,
    high: int,
    history: Optional[Sequence[Tuple[object, str]]] = None,
    retriever=None,
    difficulty: str = "",
) -> HintResult:
    """Recommend the next guess from the range and past feedback.

    Args:
        low: Lower bound of the game's guess range (inclusive).
        high: Upper bound of the game's guess range (inclusive).
        history: Sequence of ``(guess, outcome)`` pairs the player has made,
            where ``outcome`` is one of "Too High", "Too Low", or "Win".
            Malformed or unknown entries are logged and skipped.
        retriever: Optional object with a ``retrieve(query, top_k)`` method
            (see :class:`retriever.Retriever`). When supplied, the coach
            augments its tip with the most relevant knowledge-base passage.
        difficulty: Optional difficulty label ("Easy"/"Normal"/"Hard"), used
            to sharpen the retrieval query.

    Returns:
        A :class:`HintResult`. The suggestion is always within the inferred
        ``[low, high]`` bounds, and ``confidence`` is always in ``[0.0, 1.0]``.
    """
    lo = _coerce_int(low)
    hi = _coerce_int(high)
    if lo is None or hi is None:
        logger.error(
            "Invalid range low=%r high=%r; falling back to 1..100", low, high
        )
        lo, hi = 1, 100
    if lo > hi:
        logger.warning("Range inverted (low=%d > high=%d); swapping", lo, hi)
        lo, hi = hi, lo

    initial_span = hi - lo
    cur_low, cur_high = lo, hi

    applied = 0
    for entry in history or []:
        try:
            guess_raw, outcome = entry
        except (ValueError, TypeError):
            logger.warning("Skipping malformed history entry: %r", entry)
            continue

        guess = _coerce_int(guess_raw)
        if guess is None:
            logger.warning("Skipping non-numeric guess in history: %r", guess_raw)
            continue
        if outcome not in VALID_OUTCOMES:
            logger.warning("Skipping unknown outcome %r for guess %r", outcome, guess)
            continue
        if outcome == "Win":
            # Game already solved; nothing left to narrow.
            continue

        if outcome == "Too High":
            # Secret is strictly below this guess.
            cur_high = min(cur_high, guess - 1)
        elif outcome == "Too Low":
            # Secret is strictly above this guess.
            cur_low = max(cur_low, guess + 1)
        applied += 1

    # Contradictory feedback (e.g. buggy hints) can collapse the range to
    # nothing. Detect it, log it, and recover instead of crashing.
    if cur_low > cur_high:
        logger.error(
            "Contradictory history produced empty range [%d, %d]; "
            "reverting to original bounds [%d, %d]",
            cur_low,
            cur_high,
            lo,
            hi,
        )
        cur_low, cur_high = lo, hi
        suggestion = (cur_low + cur_high) // 2
        note, source, sources = _retrieve(
            retriever, "contradictory conflicting hints reset start over full range"
        )
        return HintResult(
            suggestion=suggestion,
            low=cur_low,
            high=cur_high,
            confidence=0.0,
            tip=(
                "Your past hints conflict, so I can't trust them. "
                "Let's start fresh from the middle."
            ),
            strategy="Reset (inconsistent feedback)",
            retrieved_note=note,
            retrieved_source=source,
            sources=sources,
        )

    suggestion = (cur_low + cur_high) // 2
    remaining_span = cur_high - cur_low

    if initial_span <= 0:
        confidence = 1.0
    else:
        confidence = 1.0 - (remaining_span / initial_span)
    confidence = max(0.0, min(1.0, confidence))

    # With no usable feedback yet, aiming for the middle is a reasonable
    # opening move, so report a neutral-but-not-zero confidence.
    if applied == 0:
        confidence = 0.5

    tip = _build_tip(cur_low, cur_high, suggestion, confidence)
    query = describe_situation(cur_low, cur_high, initial_span, applied, difficulty)
    note, source, sources = _retrieve(retriever, query)
    return HintResult(
        suggestion=suggestion,
        low=cur_low,
        high=cur_high,
        confidence=round(confidence, 2),
        tip=tip,
        strategy="Binary search narrowing",
        retrieved_note=note,
        retrieved_source=source,
        sources=sources,
    )
