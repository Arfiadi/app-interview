"""Compare rubric scores with human-reviewed examples stored as JSONL."""
import argparse
import json
from collections import defaultdict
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


def evaluate_records(records: list[dict[str, Any]], min_per_level: int = 20) -> dict[str, Any]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    case_ids = set()
    for record in records:
        case_id = record.get("case_id")
        if not isinstance(case_id, str) or not case_id.strip() or case_id in case_ids:
            raise ValueError("Each case_id must be a unique, non-empty string")
        case_ids.add(case_id)
        raw_level = record.get("level")
        level = LEVEL_ALIASES.get(raw_level.strip().lower()) if isinstance(raw_level, str) else None
        if not level:
            raise ValueError(f"{case_id}: unsupported level {raw_level!r}")
        grouped[level].append(
            {
                "human": _scores(record.get("human_scores"), "human_scores", case_id),
                "model": _scores(record.get("model_scores"), "model_scores", case_id),
            }
        )

    by_level = {}
    for level, examples in grouped.items():
        dimensions = {}
        for dimension in DIMENSIONS:
            errors = [item["model"][dimension] - item["human"][dimension] for item in examples]
            dimensions[dimension] = {
                "exact_agreement": round(sum(error == 0 for error in errors) / len(errors), 3),
                "within_one_point": round(sum(abs(error) <= 1 for error in errors) / len(errors), 3),
                "mean_absolute_error": round(mean(abs(error) for error in errors), 3),
                "mean_bias": round(mean(errors), 3),
            }
        by_level[level] = {"examples": len(examples), "dimensions": dimensions}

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
