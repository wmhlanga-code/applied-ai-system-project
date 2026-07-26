"""Tests for persona/tone specialization (measurable difference from baseline)."""

from hint_coach import suggest_next_guess
from personas import (
    PERSONAS,
    apply_persona,
    divergence_from_baseline,
    style_metrics,
)


def _result():
    return suggest_next_guess(1, 100, [(50, "Too High"), (25, "Too Low")])


def test_baseline_returns_original_tip():
    r = _result()
    assert apply_persona(r, "baseline") == r.tip


def test_unknown_persona_falls_back_to_baseline():
    r = _result()
    assert apply_persona(r, "does_not_exist") == r.tip


def test_all_personas_produce_nonempty_output():
    r = _result()
    for persona in PERSONAS:
        assert apply_persona(r, persona).strip()


def test_every_persona_mentions_the_suggested_guess():
    r = _result()
    for persona in PERSONAS:
        assert str(r.suggestion) in apply_persona(r, persona)


def test_drill_sergeant_is_measurably_louder():
    r = _result()
    base = style_metrics(apply_persona(r, "baseline"))
    drill = style_metrics(apply_persona(r, "drill_sergeant"))
    assert drill["caps_ratio"] > base["caps_ratio"]


def test_analyst_uses_longer_denser_words():
    r = _result()
    base = style_metrics(apply_persona(r, "baseline"))
    analyst = style_metrics(apply_persona(r, "analyst"))
    assert analyst["avg_word_len"] > base["avg_word_len"]


def test_specialized_personas_diverge_from_baseline():
    r = _result()
    base = apply_persona(r, "baseline")
    for persona in ("encourager", "analyst", "drill_sergeant"):
        divergence = divergence_from_baseline(apply_persona(r, persona), base)
        assert divergence > 0.5, f"{persona} should differ measurably from baseline"


def test_baseline_has_zero_self_divergence():
    r = _result()
    base = apply_persona(r, "baseline")
    assert divergence_from_baseline(base, base) == 0.0
