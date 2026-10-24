import pytest

from backend.scripts.evaluate_rubric_calibration import evaluate_records


def test_calibration_report_groups_by_level_and_dimension():
    scores = {"relevance": 3, "ownership": 2, "evidence": 2, "reasoning": 3}
    records = [
        {
            "case_id": "anon-1",
            "level": "Junior (1-2 tahun)",
            "human_scores": scores,
            "model_scores": {**scores, "ownership": 3},
        }
    ]

    report = evaluate_records(records, min_per_level=1)

    assert report["levels_below_minimum"] == {
        "Internship": 0,
        "Mid-Level": 0,
        "Senior": 0,
        "Managerial": 0,
    }
    assert report["by_level"]["Junior"]["dimensions"]["ownership"] == {
        "exact_agreement": 0.0,
        "within_one_point": 1.0,
        "mean_absolute_error": 1.0,
        "mean_bias": 1.0,
    }


def test_calibration_rejects_duplicate_case_ids():
    record = {
        "case_id": "anon-1",
        "level": "Senior",
        "human_scores": {"relevance": 1, "ownership": 1, "evidence": 1, "reasoning": 1},
        "model_scores": {"relevance": 1, "ownership": 1, "evidence": 1, "reasoning": 1},
    }

    with pytest.raises(ValueError, match="unique"):
        evaluate_records([record, record], min_per_level=1)
