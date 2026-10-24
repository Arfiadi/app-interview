import pytest
from unittest.mock import patch
from httpx import AsyncClient


@pytest.mark.asyncio
@patch("backend.api.interview.generate_questions")
@patch("backend.api.scoring.evaluate_answer")
async def test_scoring_uses_level_aware_rubric(mock_evaluate, mock_questions, client: AsyncClient):
    await client.post(
        "/auth/register",
        json={"username": "testuser", "email": "test@example.com", "password": "testpassword"},
    )
    login_res = await client.post(
        "/auth/token",
        data={"username": "testuser", "password": "testpassword"},
    )
    headers = {"Authorization": f"Bearer {login_res.json()['access_token']}"}

    mock_questions.return_value = ["Ceritakan keputusan sulit yang pernah Anda ambil."]
    mock_evaluate.return_value = {
        "score": 75,
        "scores": {"relevance": 3, "ownership": 3, "evidence": 2, "reasoning": 3},
        "evidence": ["Saya mengoordinasikan tim."],
        "strengths": ["Menjelaskan kontribusi pribadi."],
        "improvements": ["Tambahkan dampak yang terukur."],
        "rewritten_answer": "Contoh pengembangan tanpa mengarang hasil.",
    }

    generated = await client.post(
        "/interview/generate",
        json={
            "job_role": "Engineering Manager",
            "experience_level": "Managerial",
            "industry": "Technology",
            "num_questions": 1,
        },
        headers=headers,
    )
    assert generated.status_code == 200
    session_id = generated.json()["session_id"]

    submitted = await client.post(
        "/scoring/submit",
        json={"session_id": session_id, "question_index": 0, "answer": "Saya mengoordinasikan tim."},
        headers=headers,
    )
    assert submitted.status_code == 200
    assert submitted.json()["saved"] is True

    evaluated = await client.post(
        "/scoring/evaluate", json={"session_id": session_id}, headers=headers
    )
    assert evaluated.status_code == 200
    payload = evaluated.json()
    assert payload["overall_score"] == 75
    assert payload["results"][0]["rubric_scores"]["reasoning"] == 3
    assert payload["results"][0]["rubric_version"] == "interview-rubric-v1"

    retried = await client.post(
        "/scoring/evaluate", json={"session_id": session_id}, headers=headers
    )
    assert retried.status_code == 200
    assert retried.json() == payload
    mock_evaluate.assert_awaited_once()


@pytest.mark.asyncio
@patch("backend.api.interview.generate_questions")
async def test_evaluation_requires_every_answer(mock_questions, client: AsyncClient):
    await client.post(
        "/auth/register",
        json={"username": "testuser", "email": "test@example.com", "password": "testpassword"},
    )
    login_res = await client.post(
        "/auth/token",
        data={"username": "testuser", "password": "testpassword"},
    )
    headers = {"Authorization": f"Bearer {login_res.json()['access_token']}"}
    mock_questions.return_value = ["Pertanyaan pertama?", "Pertanyaan kedua?"]

    generated = await client.post(
        "/interview/generate",
        json={"job_role": "Designer", "experience_level": "Junior", "industry": "Design", "num_questions": 2},
        headers=headers,
    )
    session_id = generated.json()["session_id"]
    response = await client.post(
        "/scoring/evaluate", json={"session_id": session_id}, headers=headers
    )

    assert response.status_code == 409
    assert response.json()["detail"]["missing_questions"] == [1, 2]
