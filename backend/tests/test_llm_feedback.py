import json
from unittest.mock import AsyncMock, patch

import pytest

from backend.services.llm_feedback import EvaluationUnavailable, _extract_json, evaluate_answer


def _valid_evaluation():
    return {
        "scores": {"relevance": 4, "ownership": 3, "evidence": 2, "reasoning": 1},
        "evidence": ["Saya menyelesaikan tugas."],
        "strengths": ["Kontribusi dijelaskan."],
        "improvements": ["Tambahkan hasil yang terukur."],
        "rewritten_answer": "Saya mengambil tindakan dan menjelaskan hasilnya.",
    }


def test_extract_json_accepts_fenced_response_with_surrounding_text():
    expected = _valid_evaluation()
    response = f"Berikut hasilnya:\n```json\n{json.dumps(expected)}\n```"

    assert _extract_json(response) == expected


@pytest.mark.asyncio
async def test_evaluate_answer_validates_provider_json_and_computes_score():
    response = json.dumps(_valid_evaluation())
    with patch("backend.services.llm_feedback.ask_openrouter_async", new=AsyncMock(return_value=response)):
        result = await evaluate_answer("Ceritakan proyek Anda", "Saya menyelesaikan tugas.")

    assert result["score"] == 50
    assert result["scores"]["ownership"] == 3


@pytest.mark.asyncio
async def test_evaluate_answer_rejects_invalid_provider_json():
    with patch("backend.services.llm_feedback.ask_openrouter_async", new=AsyncMock(return_value='{"scores": {}}')):
        with pytest.raises(EvaluationUnavailable, match="invalid evaluation"):
            await evaluate_answer("Ceritakan proyek Anda", "Saya menyelesaikan tugas.")
