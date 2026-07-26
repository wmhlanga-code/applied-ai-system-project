"""Coach persona / tone specialization.

Same underlying recommendation, four constrained speaking styles. This is
the "specialization" stretch feature done deterministically: instead of
fine-tuning weights, each persona is a constrained template that renders the
coach's :class:`hint_coach.HintResult` in a distinct, measurably different
tone.

``style_metrics`` and ``divergence_from_baseline`` provide the objective
proof that a persona's output differs from the neutral baseline, rather than
just asserting that it "sounds different".
"""

from __future__ import annotations

import re
from typing import Callable, Dict, List

# A HintResult-like object only needs these attributes for styling.
PERSONAS: Dict[str, str] = {
    "baseline": "Neutral, factual coaching voice (the default).",
    "encourager": "Warm, upbeat cheerleader who celebrates progress.",
    "analyst": "Terse, numeric, data-first with no fluff.",
    "drill_sergeant": "Loud, clipped, imperative drill instructor.",
}


def _baseline(result) -> str:
    return result.tip


def _encourager(result) -> str:
    span = result.high - result.low
    if span <= 0:
        return f"You've got this! It has to be {result.low} — go win it! 🎉"
    return (
        f"Nice work narrowing it down! 🙌 The answer is somewhere between "
        f"{result.low} and {result.high}. Try {result.suggestion} next — "
        f"you're closing in! 💪"
    )


def _analyst(result) -> str:
    span = result.high - result.low
    if span <= 0:
        return f"Candidates: 1. Answer = {result.low}. Confidence {result.confidence:.0%}."
    return (
        f"Range [{result.low}, {result.high}], {span + 1} candidates. "
        f"Optimal next = {result.suggestion} (median). "
        f"Confidence {result.confidence:.0%}."
    )


def _drill_sergeant(result) -> str:
    span = result.high - result.low
    if span <= 0:
        return f"IT'S {result.low}. GUESS {result.low}. NO EXCUSES!"
    return (
        f"LISTEN UP! TARGET IS BETWEEN {result.low} AND {result.high}. "
        f"GUESS {result.suggestion}. MOVE!"
    )


_RENDERERS: Dict[str, Callable[[object], str]] = {
    "baseline": _baseline,
    "encourager": _encourager,
    "analyst": _analyst,
    "drill_sergeant": _drill_sergeant,
}


def apply_persona(result, persona: str = "baseline") -> str:
    """Render a HintResult's tip in the requested persona's tone.

    Unknown personas fall back to the baseline voice.
    """
    renderer = _RENDERERS.get(persona)
    if renderer is None:
        return _baseline(result)
    return renderer(result)


# --- Objective style measurement -------------------------------------------

_WORD_RE = re.compile(r"[A-Za-z']+")


def _words(text: str) -> List[str]:
    return _WORD_RE.findall(text)


def style_metrics(text: str) -> Dict[str, float]:
    """Quantify the style of a rendered tip.

    Returns metrics that objectively separate the personas:
    caps ratio, exclamation count, average word length, and word count.
    """
    words = _words(text)
    letters = [c for c in text if c.isalpha()]
    caps = [c for c in letters if c.isupper()]
    return {
        "words": float(len(words)),
        "caps_ratio": round(len(caps) / len(letters), 3) if letters else 0.0,
        "exclamations": float(text.count("!")),
        "avg_word_len": round(
            sum(len(w) for w in words) / len(words), 2
        ) if words else 0.0,
    }


def divergence_from_baseline(styled: str, baseline: str) -> float:
    """Jaccard *distance* between the word sets of two renderings (0-1).

    1.0 means no shared vocabulary; 0.0 means identical vocabulary. This is
    the measurable proof that a persona's output differs from the baseline.
    """
    a = {w.lower() for w in _words(styled)}
    b = {w.lower() for w in _words(baseline)}
    if not a and not b:
        return 0.0
    intersection = len(a & b)
    union = len(a | b)
    return round(1.0 - intersection / union, 3) if union else 0.0
