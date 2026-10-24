"""Compare rubric scores with human-reviewed examples stored as JSONL."""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from typing import Any

from backend.services.evaluation_rubric import DIMENSIONS, RUBRIC_VERSION

LEVEL_ALIASES = {
    "internship": "Internship",
    "intern": "Internship",
    "junior": "Junior",
    "junior (1-2 tahun)": "Junior",
    "entry": "Junior",
    "mid": "Mid-Level",
    "mid-level": "Mid-Level",
    "mid-level (3-5 tahun)": "Mid-Level",
    "senior": "Senior",
    "managerial": "Managerial",
    "manager": "Managerial",
}
LEVELS = tuple(dict.fromkeys(LEVEL_ALIASES.values()))


def _scores(value: Any, field: str, case_id: str) -> dict[str, int]:
    if not isinstance(value, dict) or set(value) != set(DIMENSIONS):
        raise ValueError(f"{case_id}: {field} must contain exactly {', '.join(DIMENSIONS)}")
    if any(type(score) is not int or not 1 <= score <= 4 for score in value.values()):
        raise ValueError(f"{case_id}: {field} scores must be integers from 1 to 4")
    return value


def _agreement_metrics(reference: list[int], candidate: list[int]) -> dict[str, float | None]:
    errors = [right - left for left, right in zip(reference, candidate)]
    exact = sum(error == 0 for error in errors)
    within_one = sum(abs(error) <= 1 for error in errors)
    observed_disagreement = mean((error / 3) ** 2 for error in errors)
    reference_counts = Counter(reference)
    candidate_counts = Counter(candidate)
    expected_disagreement = sum(
        (left - right) ** 2 / 9 * reference_counts[left] * candidate_counts[right] / len(errors) ** 2
        for left in range(1, 5)
        for right in range(1, 5)
    )
    weighted_kappa = (
        None
        if expected_disagreement == 0
        else round(1 - observed_disagreement / expected_disagreement, 3)
    )
    return {
        "exact_agreement": round(exact / len(errors), 3),
        "within_one_point": round(within_one / len(errors), 3),
        "mean_absolute_error": round(mean(abs(error) for error in errors), 3),
        "mean_bias": round(mean(errors), 3),
        "quadratic_weighted_kappa": weighted_kappa,
    }


def evaluate_records(records: list[dict[str, Any]], min_per_level: int = 20) -> dict[str, Any]:
    if min_per_level < 1:
        raise ValueError("min_per_level must be positive")
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    case_ids = set()
    reviewer_pairs = {}
    for record in records:
        case_id = record.get("case_id")
        if not isinstance(case_id, str) or not case_id.strip() or case_id in case_ids:
            raise ValueError("Each case_id must be a unique, non-empty string")
        unexpected_fields = set(record) - {
            "case_id",
            "level",
            "reviewers",
            "adjudicated_scores",
            "model_scores",
        }
        if unexpected_fields:
            raise ValueError(f"{case_id}: unsupported fields: {', '.join(sorted(unexpected_fields))}")
        case_ids.add(case_id)
        raw_level = record.get("level")
        level = LEVEL_ALIASES.get(raw_level.strip().lower()) if isinstance(raw_level, str) else None
        if not level:
            raise ValueError(f"{case_id}: unsupported level {raw_level!r}")
        reviewers = record.get("reviewers")
        if not isinstance(reviewers, list) or len(reviewers) != 2:
            raise ValueError(f"{case_id}: reviewers must contain exactly two independent reviewers")
        reviewer_ids = [
            reviewer.get("reviewer_id", "").strip().lower()
            if isinstance(reviewer, dict) and isinstance(reviewer.get("reviewer_id"), str)
            else ""
            for reviewer in reviewers
        ]
        if not all(reviewer_ids) or reviewer_ids[0] == reviewer_ids[1]:
            raise ValueError(f"{case_id}: reviewer IDs must be distinct, non-empty anonymous IDs")
        if any(set(reviewer) != {"reviewer_id", "scores"} for reviewer in reviewers):
            raise ValueError(f"{case_id}: reviewer records may contain only reviewer_id and scores")
        reviewer_pair = tuple(sorted(reviewer_ids))
        if level in reviewer_pairs and reviewer_pairs[level] != reviewer_pair:
            raise ValueError(f"{case_id}: each level must use the same reviewer pair across examples")
        reviewer_pairs[level] = reviewer_pair
        reviewers = sorted(reviewers, key=lambda reviewer: reviewer["reviewer_id"].strip().lower())
        grouped[level].append(
            {
                "reviewer_1": _scores(reviewers[0].get("scores"), "reviewers[0].scores", case_id),
                "reviewer_2": _scores(reviewers[1].get("scores"), "reviewers[1].scores", case_id),
                "adjudicated": _scores(record.get("adjudicated_scores"), "adjudicated_scores", case_id),
                "model": _scores(record.get("model_scores"), "model_scores", case_id),
            }
        )

    by_level = {}
    for level, examples in grouped.items():
        reviewer_agreement = {}
        model_vs_adjudicated = {}
        reviewer_disagreements = {}
        for dimension in DIMENSIONS:
            reviewer_1 = [item["reviewer_1"][dimension] for item in examples]
            reviewer_2 = [item["reviewer_2"][dimension] for item in examples]
            adjudicated = [item["adjudicated"][dimension] for item in examples]
            model = [item["model"][dimension] for item in examples]
            reviewer_agreement[dimension] = _agreement_metrics(reviewer_1, reviewer_2)
            model_vs_adjudicated[dimension] = _agreement_metrics(adjudicated, model)
            reviewer_disagreements[dimension] = sum(a != b for a, b in zip(reviewer_1, reviewer_2))
        by_level[level] = {
            "examples": len(examples),
            "reviewer_ids": list(reviewer_pairs[level]),
            "reviewer_agreement": reviewer_agreement,
            "reviewer_disagreements": reviewer_disagreements,
            "model_vs_adjudicated": model_vs_adjudicated,
        }

    missing_or_small = {
        level: len(grouped.get(level, []))
        for level in LEVELS
        if len(grouped.get(level, [])) < min_per_level
    }
    return {
        "rubric_version": RUBRIC_VERSION,
        "total_examples": len(records),
        "minimum_examples_per_level": min_per_level,
        "levels_below_minimum": missing_or_small,
        "by_level": by_level,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path, help="Human-reviewed JSONL dataset")
    parser.add_argument("--min-per-level", type=int, default=20)
    args = parser.parse_args()
    if args.min_per_level < 1:
        parser.error("--min-per-level must be positive")

    records = []
    with args.dataset.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, start=1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                parser.error(f"line {line_number}: invalid JSON ({exc})")
            if not isinstance(record, dict):
                parser.error(f"line {line_number}: expected a JSON object")
            records.append(record)

    try:
        report = evaluate_records(records, args.min_per_level)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if report["levels_below_minimum"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
