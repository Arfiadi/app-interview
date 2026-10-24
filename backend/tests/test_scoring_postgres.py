import asyncio
import os
import uuid
from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlmodel import SQLModel

from backend.core.database import get_session
from backend.core.config import settings
from backend.main import app
from backend.models import db_models  # noqa: F401 - register model metadata


@pytest.mark.postgres
@pytest.mark.asyncio
async def test_postgres_evaluation_concurrency_quota_and_history_deletion(monkeypatch):
    database_url = os.getenv("TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("Set TEST_DATABASE_URL to a disposable PostgreSQL database ending in _test")

    url = make_url(database_url)
    if url.drivername != "postgresql+asyncpg" or not (url.database or "").endswith("_test"):
        pytest.fail("TEST_DATABASE_URL must use asyncpg and a database name ending in _test")

    schema = f"codex_it_{uuid.uuid4().hex[:12]}"
    admin_engine = create_async_engine(database_url)
    test_engine = None
    try:
        async with admin_engine.begin() as connection:
            await connection.exec_driver_sql(f'CREATE SCHEMA "{schema}"')

        test_engine = create_async_engine(
            database_url,
            connect_args={"server_settings": {"search_path": schema}},
        )
        async with test_engine.begin() as connection:
            await connection.run_sync(SQLModel.metadata.create_all)

        session_factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)

        async def override_get_session() -> AsyncIterator[AsyncSession]:
            async with session_factory() as session:
                yield session

        app.dependency_overrides[get_session] = override_get_session
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            register = await client.post(
                "/auth/register",
                json={"username": "concurrency", "email": "concurrency@example.com", "password": "testpassword"},
            )
            assert register.status_code == 200
            login = await client.post(
                "/auth/token", data={"username": "concurrency", "password": "testpassword"}
            )
            headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

            async def generate_questions(*args, **kwargs):
                return ["Ceritakan keputusan yang pernah Anda ambil."]

            async def evaluate_answer(**kwargs):
                nonlocal calls
                calls += 1
                provider_started.set()
                await asyncio.wait_for(release_provider.wait(), timeout=15)
                return {
                    "score": 75,
                    "scores": {"relevance": 3, "ownership": 3, "evidence": 2, "reasoning": 3},
                    "evidence": ["Saya memimpin proses."],
                    "strengths": ["Menjelaskan kontribusi."],
                    "improvements": ["Sertakan dampak."],
                    "rewritten_answer": "Contoh jawaban yang lebih jelas.",
                }

            monkeypatch.setattr("backend.api.interview.generate_questions", generate_questions)
            monkeypatch.setattr("backend.api.scoring.evaluate_answer", evaluate_answer)
            generated = await client.post(
                "/interview/generate",
                json={"job_role": "Engineer", "experience_level": "Senior", "industry": "Tech", "num_questions": 1},
                headers=headers,
            )
            assert generated.status_code == 200
            session_id = generated.json()["session_id"]
            submitted = await client.post(
                "/scoring/submit",
                json={"session_id": session_id, "question_index": 0, "answer": "Saya memimpin proses."},
                headers=headers,
            )
            assert submitted.status_code == 200

            calls = 0
            provider_started = asyncio.Event()
            release_provider = asyncio.Event()
            first = asyncio.create_task(
                client.post("/scoring/evaluate", json={"session_id": session_id}, headers=headers)
            )
            await asyncio.wait_for(provider_started.wait(), timeout=5)
            second = asyncio.create_task(
                client.post("/scoring/evaluate", json={"session_id": session_id}, headers=headers)
            )
            await asyncio.sleep(0.2)
            release_provider.set()
            first_response, second_response = await asyncio.gather(first, second)

            assert sorted([first_response.status_code, second_response.status_code]) == [200, 409]
            completed_response = first_response if first_response.status_code == 200 else second_response
            retry = await client.post(
                "/scoring/evaluate", json={"session_id": session_id}, headers=headers
            )
            assert retry.status_code == 200
            assert retry.json() == completed_response.json()
            assert calls == 1

            # A second concurrency case proves the per-user question budget is atomic
            # across different sessions, not just protected by the per-session claim.
            monkeypatch.setattr(settings, "DAILY_EVALUATION_QUESTIONS_PER_USER", 2)
            calls = 0
            provider_started = asyncio.Event()
            release_provider = asyncio.Event()
            session_ids = []
            for _ in range(2):
                next_session = await client.post(
                    "/interview/generate",
                    json={"job_role": "Engineer", "experience_level": "Senior", "industry": "Tech", "num_questions": 1},
                    headers=headers,
                )
                session_id = next_session.json()["session_id"]
                session_ids.append(session_id)
                saved = await client.post(
                    "/scoring/submit",
                    json={"session_id": session_id, "question_index": 0, "answer": "Saya memimpin proses."},
                    headers=headers,
                )
                assert saved.status_code == 200

            evaluations = [
                asyncio.create_task(
                    client.post("/scoring/evaluate", json={"session_id": item}, headers=headers)
                )
                for item in session_ids
            ]
            await asyncio.wait_for(provider_started.wait(), timeout=5)
            await asyncio.sleep(0.2)
            release_provider.set()
            quota_responses = await asyncio.gather(*evaluations)

            assert sorted(response.status_code for response in quota_responses) == [200, 429]
            assert calls == 1

            deleted = await client.delete("/history/all", headers=headers)
            assert deleted.status_code == 200
            assert deleted.json() == {"status": "ok", "deleted_sessions": 3}
            assert (await client.get("/history/all", headers=headers)).json() == []
    finally:
        app.dependency_overrides.clear()
        if test_engine is not None:
            await test_engine.dispose()
        async with admin_engine.begin() as connection:
            await connection.exec_driver_sql(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
        await admin_engine.dispose()
