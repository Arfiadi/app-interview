from typing import Any


RUBRIC_VERSION = "interview-rubric-v1"

LEVEL_EXPECTATIONS = {
    "internship": (
        "Internship: nilai pemahaman dasar, kemauan belajar, kontribusi pada proyek atau tugas, "
        "dan kemampuan menjelaskan langkah dengan jujur. Jangan menuntut kepemimpinan atau dampak bisnis besar."
    ),
    "junior": (
        "Junior: nilai penguasaan fundamental, eksekusi tugas dengan arahan yang wajar, "
        "kontribusi pribadi, dan kemampuan belajar dari hasil. Jangan menuntut strategi organisasi."
    ),
    "mid": (
        "Mid-level: nilai kemandirian, pemecahan masalah, prioritas, trade-off, "
        "kolaborasi, dan dampak yang dapat dijelaskan."
    ),
    "senior": (
        "Senior: nilai keputusan teknis atau profesional yang kompleks, dampak lintas tim/sistem, "
        "pengaruh tanpa otoritas, mentoring, dan pengelolaan risiko."
    ),
    "managerial": (
        "Managerial: nilai arah strategi, kualitas keputusan, pengembangan tim, "
        "pengelolaan kinerja dan risiko, serta dampak organisasi."
    ),
}

DIMENSIONS = {
    "relevance": "Relevansi terhadap pertanyaan dan kompetensi role",
    "ownership": "Kejelasan kontribusi dan tindakan pribadi kandidat",
    "evidence": "Kekonkretan bukti, konteks, atau hasil yang disampaikan",
    "reasoning": "Kualitas penalaran, trade-off, dan refleksi yang sesuai level",
}


def level_expectation(level: str) -> str:
    normalized = (level or "").strip().lower()
    if "intern" in normalized:
        key = "internship"
    elif "junior" in normalized or "entry" in normalized:
        key = "junior"
    elif "mid" in normalized or "intermediate" in normalized:
        key = "mid"
    elif "senior" in normalized or "lead" in normalized:
        key = "senior"
    elif "manager" in normalized or "director" in normalized:
        key = "managerial"
    else:
        key = "mid"
    return LEVEL_EXPECTATIONS[key]


def score_from_rubric(scores: dict[str, int]) -> int:
    """Map four 1–4 criterion scores to a transparent 0–100 practice score."""
    if set(scores) != set(DIMENSIONS):
        raise ValueError("Rubric dimensions are incomplete")
    if any(not isinstance(value, int) or value < 1 or value > 4 for value in scores.values()):
        raise ValueError("Rubric scores must be integers from 1 to 4")
    return round((sum(scores.values()) - len(DIMENSIONS)) / (3 * len(DIMENSIONS)) * 100)


def validate_evaluation(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError("Evaluation response must be an object")
    scores = value.get("scores")
    if not isinstance(scores, dict) or set(scores) != set(DIMENSIONS):
        raise ValueError("Evaluation response is missing rubric scores")
    normalized_scores = {}
    for key, score in scores.items():
        if isinstance(score, bool) or not isinstance(score, int) or score < 1 or score > 4:
            raise ValueError("Rubric scores must be integers from 1 to 4")
        normalized_scores[key] = score

    def text_list(key: str, limit: int = 4) -> list[str]:
        raw = value.get(key)
        if not isinstance(raw, list):
            raise ValueError(f"Evaluation response field {key} must be a list")
        return [item.strip()[:500] for item in raw[:limit] if isinstance(item, str) and item.strip()]

    evidence = text_list("evidence", 3)
    strengths = text_list("strengths", 3)
    improvements = text_list("improvements", 3)
    if not strengths or not improvements:
        raise ValueError("Evaluation must include at least one strength and improvement")
    rewritten_answer = value.get("rewritten_answer", "")
    if not isinstance(rewritten_answer, str) or not rewritten_answer.strip():
        raise ValueError("rewritten_answer must be non-empty text")

    return {
        "scores": normalized_scores,
        "evidence": evidence,
        "strengths": strengths,
        "improvements": improvements,
        "rewritten_answer": rewritten_answer.strip()[:4000],
        "score": score_from_rubric(normalized_scores),
    }
