import pytest

from backend.scripts.evaluate_rubric_calibration import evaluate_records


def _record(case_id="anon-1", reviewer_1=None, reviewer_2=None, adjudicated=None, model=None):
    baseline = {"relevance": 3, "ownership": 2, "evidence": 2, "reasoning": 3}
    return {
        "case_id": case_id,
        "level": "Junior (1-2 tahun)",
        "reviewers": [
            {"reviewer_id": "rater-a", "scores": reviewer_1 or baseline},
            {"reviewer_id": "rater-b", "scores": reviewer_2 or baseline},
        ],
        "adjudicated_scores": adjudicated or baseline,
        "model_scores": model or baseline,
    }


def test_calibration_reports_reviewer_and_model_agreement_by_level_and_dimension():
    reviewer_2 = {"relevance": 3, "ownership": 3, "evidence": 2, "reasoning": 3}
    record = _record(
        reviewer_2=reviewer_2,
        adjudicated=reviewer_2,
        model={"relevance": 3, "ownership": 3, "evidence": 3, "reasoning": 2},
    )

    report = evaluate_records([record], min_per_level=1)
    level_report = report["by_level"]["Junior"]

    assert report["levels_below_minimum"] == {
        "Internship": 0,
        "Mid-Level": 0,
        "Senior": 0,
        "Managerial": 0,
    }
    assert level_report["reviewer_agreement"]["ownership"]["within_one_point"] == 1.0
    assert level_report["reviewer_agreement"]["ownership"]["quadratic_weighted_kappa"] == 0.0
    assert level_report["reviewer_disagreements"]["ownership"] == 1
    assert level_report["model_vs_adjudicated"]["ownership"]["exact_agreement"] == 1.0
    assert level_report["model_vs_adjudicated"]["evidence"]["mean_bias"] == 1.0


def test_weighted_kappa_is_undefined_when_reviewers_have_no_expected_disagreement():
    report = evaluate_records([_record()], min_per_level=1)

    assert report["by_level"]["Junior"]["reviewer_agreement"]["relevance"][
        "quadratic_weighted_kappa"
    ] is None


def test_reviewer_pair_is_stable_and_ordered_anonymously_per_level():
    first = _record()
    second = _record(case_id="anon-2")
    second["reviewers"].reverse()

    report = evaluate_records([first, second], min_per_level=2)

    assert report["by_level"]["Junior"]["reviewer_ids"] == ["rater-a", "rater-b"]
    assert report["by_level"]["Junior"]["reviewer_agreement"]["ownership"]["mean_bias"] == 0.0


def test_calibration_rejects_duplicate_case_ids():
    record = _record()

    with pytest.raises(ValueError, match="unique"):
        evaluate_records([record, record], min_per_level=1)


def test_calibration_requires_two_distinct_reviewers_and_adjudicated_scores():
    same_reviewer = _record()
    same_reviewer["reviewers"][1]["reviewer_id"] = "rater-a"
    with pytest.raises(ValueError, match="distinct"):
        evaluate_records([same_reviewer], min_per_level=1)

    missing_adjudication = _record()
    del missing_adjudication["adjudicated_scores"]
    with pytest.raises(ValueError, match="adjudicated_scores"):
        evaluate_records([missing_adjudication], min_per_level=1)


def test_calibration_rejects_changing_reviewer_pair_within_a_level():
    first = _record()
    second = _record(case_id="anon-2")
    second["reviewers"][0]["reviewer_id"] = "rater-c"
    second["reviewers"][1]["reviewer_id"] = "rater-d"

    with pytest.raises(ValueError, match="same reviewer pair"):
        evaluate_records([first, second], min_per_level=1)


def test_calibration_rejects_raw_answer_fields_and_invalid_minimum():
    record = _record()
    record["raw_answer"] = "Identifiable interview text"
    with pytest.raises(ValueError, match="unsupported fields.*raw_answer"):
        evaluate_records([record], min_per_level=1)

    with pytest.raises(ValueError, match="positive"):
        evaluate_records([], min_per_level=0)
