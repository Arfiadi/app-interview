import pytest

from backend.services.evaluation_rubric import (
    DIMENSIONS,
    level_expectation,
    score_from_rubric,
    validate_evaluation,
)


@pytest.mark.parametrize(
    ("level", "expected"),
    [
        ("Internship", "Internship"),
        ("Junior (1-2 tahun)", "Junior"),
        ("Mid-Level (3-5 tahun)", "Mid-level"),
        ("Senior (5+ tahun)", "Senior"),
        ("Managerial", "Managerial"),
    ],
)
def test_level_expectations_cover_all_user_levels(level, expected):
    assert expected in level_expectation(level)


def test_score_is_normalized_from_rubric_range():
    assert score_from_rubric({key: 1 for key in DIMENSIONS}) == 0
    assert score_from_rubric({key: 4 for key in DIMENSIONS}) == 100


def test_evaluation_rejects_missing_rubric_dimension():
    response = {
        "scores": {"relevance": 3, "ownership": 3, "evidence": 3},
        "evidence": [],
        "strengths": ["Kekuatan"],
        "improvements": ["Perbaikan"],
        "rewritten_answer": "Contoh",
    }
    with pytest.raises(ValueError):
        validate_evaluation(response)
