"""Reliability tests for the deterministic AI Hint Coach.

These tests are the automated proof that the coach behaves correctly:
they cover normal narrowing, confidence bounds, error handling,
contradictory feedback, and the no-secret-leakage guarantee.
"""

import inspect

from hint_coach import HintResult, suggest_next_guess


# --- Basic behavior ---

def test_empty_history_suggests_middle():
    result = suggest_next_guess(1, 100, [])
    assert result.suggestion == 50  # (1 + 100) // 2
    assert result.low == 1 and result.high == 100
    assert result.confidence == 0.5  # neutral opening confidence


def test_none_history_is_treated_as_empty():
    result = suggest_next_guess(1, 100, None)
    assert result.suggestion == 50
    assert result.confidence == 0.5


def test_too_high_narrows_upper_bound():
    result = suggest_next_guess(1, 100, [(50, "Too High")])
    assert result.high == 49
    assert result.low == 1
    assert result.suggestion == 25  # (1 + 49) // 2


def test_too_low_narrows_lower_bound():
    result = suggest_next_guess(1, 100, [(50, "Too Low")])
    assert result.low == 51
    assert result.high == 100
    assert result.suggestion == 75  # (51 + 100) // 2


def test_combined_feedback_converges():
    history = [(50, "Too High"), (25, "Too Low"), (37, "Too Low")]
    result = suggest_next_guess(1, 100, history)
    assert result.low == 38
    assert result.high == 49
    assert 38 <= result.suggestion <= 49


def test_suggestion_always_within_bounds():
    history = [(50, "Too High"), (25, "Too Low")]
    result = suggest_next_guess(1, 100, history)
    assert result.low <= result.suggestion <= result.high


# --- Confidence scoring ---

def test_confidence_within_unit_interval():
    for history in ([], [(50, "Too High")], [(50, "Too High"), (25, "Too Low")]):
        result = suggest_next_guess(1, 100, history)
        assert 0.0 <= result.confidence <= 1.0


def test_confidence_increases_as_range_narrows():
    wide = suggest_next_guess(1, 100, [(50, "Too High")])
    narrow = suggest_next_guess(1, 100, [(50, "Too High"), (25, "Too Low")])
    assert narrow.confidence > wide.confidence


def test_confidence_is_high_when_range_is_tiny():
    # Secret pinned to a single value.
    result = suggest_next_guess(1, 100, [(41, "Too Low"), (43, "Too High")])
    assert result.low == 42 and result.high == 42
    assert result.confidence >= 0.9


# --- Error handling & robustness ---

def test_malformed_history_entry_is_skipped():
    # A stray, non-pair entry should be ignored, not crash.
    result = suggest_next_guess(1, 100, [(50, "Too High"), "garbage", 42])
    assert result.high == 49  # only the valid entry was applied


def test_non_numeric_guess_is_skipped():
    result = suggest_next_guess(1, 100, [("abc", "Too High"), (50, "Too Low")])
    assert result.low == 51  # the numeric entry still applied


def test_unknown_outcome_is_skipped():
    result = suggest_next_guess(1, 100, [(50, "Sideways")])
    assert result.low == 1 and result.high == 100  # nothing narrowed


def test_win_outcome_does_not_narrow():
    result = suggest_next_guess(1, 100, [(50, "Win")])
    assert result.low == 1 and result.high == 100


def test_string_guess_is_coerced():
    # Mirrors the app's even-attempt quirk where values arrive as strings.
    result = suggest_next_guess(1, 100, [("50", "Too High")])
    assert result.high == 49


def test_inverted_range_is_swapped():
    result = suggest_next_guess(100, 1, [])
    assert result.low == 1 and result.high == 100


def test_invalid_range_falls_back_to_default():
    result = suggest_next_guess("x", None, [])
    assert result.low == 1 and result.high == 100


def test_contradictory_history_resets_with_zero_confidence():
    # "Too Low" at 60 then "Too High" at 40 is impossible (60 < secret < 40).
    history = [(60, "Too Low"), (40, "Too High")]
    result = suggest_next_guess(1, 100, history)
    assert result.confidence == 0.0
    assert result.low == 1 and result.high == 100  # reverted to original
    assert "conflict" in result.tip.lower()


# --- Safety: the coach can never reveal the secret ---

def test_coach_signature_has_no_secret_parameter():
    params = inspect.signature(suggest_next_guess).parameters
    assert "secret" not in params, "Coach must not receive the secret number"


def test_tip_never_asserts_an_exact_answer_prematurely():
    # With a wide range the tip should offer a range, not a single number.
    result = suggest_next_guess(1, 100, [])
    assert "between" in result.tip.lower()


def test_result_is_hint_result_instance():
    assert isinstance(suggest_next_guess(1, 100, []), HintResult)
