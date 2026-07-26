"""Tests for the RAG retriever."""

from retriever import Retriever


def _r():
    return Retriever()


def test_loads_multiple_sources():
    r = _r()
    assert len(r.sources) >= 3  # strategies, difficulty_notes, common_mistakes
    assert "strategies.md" in r.sources


def test_chunks_are_split_by_heading():
    r = _r()
    # Every chunk carries a heading title and a source.
    assert all(c.title and c.source for c in r.chunks)
    assert len(r.chunks) > len(r.sources)  # multiple sections per file


def test_opening_query_retrieves_opening_chunk():
    top = _r().retrieve("opening first guess wide range aim middle", top_k=1)
    assert top
    assert "opening" in top[0].title.lower()


def test_hard_mode_query_retrieves_difficulty_note():
    top = _r().retrieve("hard mode 1 to 100 only 5 attempts", top_k=1)
    assert top
    assert top[0].source == "difficulty_notes.md"


def test_scores_are_sorted_descending():
    hits = _r().retrieve("binary search narrowing bisect half range", top_k=3)
    scores = [h.score for h in hits]
    assert scores == sorted(scores, reverse=True)


def test_unrelated_query_returns_no_hits():
    # Vocabulary with no overlap should score zero everywhere.
    assert _r().retrieve("photosynthesis chlorophyll banana") == []


def test_top_k_limits_results():
    assert len(_r().retrieve("guess range strategy", top_k=2)) <= 2
