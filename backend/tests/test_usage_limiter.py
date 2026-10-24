from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient

from backend.core.config import settings
from backend.services.usage_limiter import consume_usage


@pytest.mark.asyncio
async def test_usage_counter_enforces_limit_and_resets_window(db_session):
    now = datetime(2026, 10, 24, 10, 15, 30)
    kwargs = {
        "db": db_session,
        "subject_key": "user:test",
        "action": "evaluation_questions",
        "limit": 3,
        "window": "day",
        "now": now,
    }

    assert await consume_usage(**kwargs, units=2) is True
    assert await consume_usage(**kwargs, units=1) is True
    assert await consume_usage(**kwargs, units=1) is False
    assert await consume_usage(**{**kwargs, "now": now + timedelta(days=1)}, units=1) is True


@pytest.mark.asyncio
async def test_login_rate_limit_applies_by_ip_and_identity(monkeypatch, client: AsyncClient):
    await client.post(
        "/auth/register",
        json={"username": "loginlimit", "email": "loginlimit@example.com", "password": "testpassword"},
    )
    monkeypatch.setattr(settings, "LOGIN_ATTEMPTS_PER_IP_PER_MINUTE", 100)
    monkeypatch.setattr(settings, "LOGIN_ATTEMPTS_PER_IDENTITY_IP_PER_15_MINUTES", 1)

    first = await client.post("/auth/token", data={"username": "loginlimit", "password": "wrong"})
    second = await client.post("/auth/token", data={"username": "loginlimit", "password": "wrong"})

    assert first.status_code == 401
    assert second.status_code == 429
    assert second.headers["retry-after"] == "900"


@pytest.mark.asyncio
@patch("backend.api.interview.generate_questions", new_callable=AsyncMock)
async def test_generation_rate_limit_stops_before_provider(mock_questions, monkeypatch, client: AsyncClient):
    await client.post(
        "/auth/register",
        json={"username": "sessionlimit", "email": "sessionlimit@example.com", "password": "testpassword"},
    )
    login = await client.post("/auth/token", data={"username": "sessionlimit", "password": "testpassword"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    monkeypatch.setattr(settings, "DAILY_INTERVIEW_SESSIONS_PER_USER", 1)
    mock_questions.return_value = ["Pertanyaan latihan?"]
    payload = {"job_role": "Engineer", "experience_level": "Mid", "industry": "Tech", "num_questions": 1}

    first = await client.post("/interview/generate", json=payload, headers=headers)
    second = await client.post("/interview/generate", json=payload, headers=headers)

    assert first.status_code == 200
    assert second.status_code == 429
    mock_questions.assert_awaited_once()


@pytest.mark.asyncio
@patch("backend.api.interview.generate_questions", new_callable=AsyncMock)
async def test_service_wide_generation_quota_is_shared_across_accounts(
    mock_questions, monkeypatch, client: AsyncClient
):
    accounts = [
        ("globalone", "globalone@example.com"),
        ("globaltwo", "globaltwo@example.com"),
    ]
    tokens = []
    for username, email in accounts:
        await client.post(
            "/auth/register",
            json={"username": username, "email": email, "password": "testpassword"},
        )
        login = await client.post("/auth/token", data={"username": username, "password": "testpassword"})
        tokens.append(login.json()["access_token"])

    monkeypatch.setattr(settings, "GLOBAL_DAILY_INTERVIEW_SESSIONS", 1)
    mock_questions.return_value = ["Pertanyaan latihan?"]
    payload = {"job_role": "Engineer", "experience_level": "Mid", "industry": "Tech", "num_questions": 1}
    responses = [
        await client.post(
            "/interview/generate",
            json=payload,
            headers={"Authorization": f"Bearer {token}"},
        )
        for token in tokens
    ]

    assert [response.status_code for response in responses] == [200, 429]
    mock_questions.assert_awaited_once()


@pytest.mark.asyncio
@patch("backend.api.interview.generate_questions", new_callable=AsyncMock)
@patch("backend.api.scoring.evaluate_answer", new_callable=AsyncMock)
async def test_evaluation_quota_counts_questions_before_provider(
    mock_evaluate, mock_questions, monkeypatch, client: AsyncClient
):
    await client.post(
        "/auth/register",
        json={"username": "evaluationlimit", "email": "evaluationlimit@example.com", "password": "testpassword"},
    )
    login = await client.post(
        "/auth/token", data={"username": "evaluationlimit", "password": "testpassword"}
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    mock_questions.return_value = ["Pertanyaan pertama?", "Pertanyaan kedua?"]
    generated = await client.post(
        "/interview/generate",
        json={"job_role": "Engineer", "experience_level": "Senior", "industry": "Tech", "num_questions": 2},
        headers=headers,
    )
    session_id = generated.json()["session_id"]
    for question_index in range(2):
        response = await client.post(
            "/scoring/submit",
            json={"session_id": session_id, "question_index": question_index, "answer": "Jawaban contoh."},
            headers=headers,
        )
        assert response.status_code == 200

    monkeypatch.setattr(settings, "DAILY_EVALUATION_QUESTIONS_PER_USER", 1)
    evaluated = await client.post("/scoring/evaluate", json={"session_id": session_id}, headers=headers)

    assert evaluated.status_code == 429
    assert evaluated.headers["retry-after"] == "86400"
    mock_evaluate.assert_not_awaited()
