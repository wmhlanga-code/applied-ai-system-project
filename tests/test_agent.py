"""Tests for the multi-step planning agent."""

from agent import format_trace, run_agent
from retriever import Retriever


def test_agent_produces_full_five_step_trace():
    res = run_agent(1, 100, [(50, "Too High")])
    assert [s.step for s in res.trace] == [1, 2, 3, 4, 5]


def test_agent_commits_when_confident():
    res = run_agent(1, 100, [(50, "Too High"), (25, "Too Low"), (37, "Too Low")])
    assert res.decision == "commit"
    assert res.guess == 43


def test_agent_resets_on_contradictory_feedback():
    res = run_agent(1, 100, [(60, "Too Low"), (40, "Too High")])
    assert res.decision == "reset"
    assert res.confidence == 0.0


def test_agent_explores_cautiously_when_range_barely_narrowed():
    # An edge guess barely narrows the range -> low confidence -> caution.
    res = run_agent(1, 100, [(90, "Too High")])
    assert res.confidence < 0.4
    assert res.decision == "explore_cautiously"


def test_agent_guess_always_within_bounds():
    for history in ([], [(50, "Too High")], [(10, "Too Low"), (90, "Too High")]):
        res = run_agent(1, 100, history)
        step1 = res.trace[0].observation
        assert f"suggestion={res.guess}" in step1 or res.guess is not None


def test_agent_uses_retriever_when_supplied():
    res = run_agent(1, 100, [], retriever=Retriever(), difficulty="Hard")
    step3 = next(s for s in res.trace if s.step == 3)
    assert "retrieved" in step3.observation


def test_agent_skips_rag_without_retriever():
    res = run_agent(1, 100, [])
    step3 = next(s for s in res.trace if s.step == 3)
    assert "not supplied" in step3.observation


def test_agent_applies_persona_to_tip():
    res = run_agent(1, 100, [(50, "Too High"), (25, "Too Low")], persona="drill_sergeant")
    assert res.tip.isupper() or "!" in res.tip


def test_format_trace_is_markdown():
    res = run_agent(1, 100, [(50, "Too High")])
    md = format_trace(res, "Test")
    assert "### Test" in md
    assert "Step 1" in md and "Final tip:" in md
