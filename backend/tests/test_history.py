import uuid

import pytest
from sqlmodel import select

from backend.models.db_models import AnswerDB, EvaluationDB, SessionDB


@pytest.mark.asyncio
async def test_deleting_history_removes_answers_and_evaluation(client, db_session):
    registration = await client.post(
        "/auth/register",
        json={"username": "deleteuser", "email": "delete@example.com", "password": "testpassword"},
    )
    assert registration.status_code == 200
    login = await client.post("/auth/token", data={"username": "deleteuser", "password": "testpassword"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    session_id = uuid.uuid4()
    db_session.add(
        SessionDB(
            id=session_id,
            user_id=uuid.UUID(registration.json()["id"]),
            job_role="Engineer",
            experience_level="Senior",
            industry="Tech",
            num_questions=1,
            questions=["Pertanyaan"],
            ideal_answers=[""],
            status="completed",
        )
    )
    await db_session.commit()
    db_session.add(AnswerDB(session_id=session_id, question_index=0, user_answer="Jawaban privat"))
    db_session.add(EvaluationDB(session_id=session_id, overall_score=75, per_question_results=[]))
    await db_session.commit()

    deleted = await client.delete(f"/history/delete/{session_id}", headers=headers)

    assert deleted.status_code == 200
    for model in (SessionDB, AnswerDB, EvaluationDB):
        identity_field = model.id if model is SessionDB else model.session_id
        result = await db_session.execute(select(model).where(identity_field == session_id))
        assert result.scalars().all() == []


@pytest.mark.asyncio
async def test_delete_all_history_includes_unfinished_sessions(client, db_session):
    registration = await client.post(
        "/auth/register",
        json={"username": "deleteall", "email": "deleteall@example.com", "password": "testpassword"},
    )
    login = await client.post("/auth/token", data={"username": "deleteall", "password": "testpassword"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    session_id = uuid.uuid4()
    db_session.add(
        SessionDB(
            id=session_id,
            user_id=uuid.UUID(registration.json()["id"]),
            job_role="Engineer",
            experience_level="Junior",
            industry="Tech",
            num_questions=1,
            questions=["Pertanyaan"],
            ideal_answers=[""],
            status="active",
        )
    )
    await db_session.commit()
    db_session.add(AnswerDB(session_id=session_id, question_index=0, user_answer="Jawaban aktif"))
    await db_session.commit()

    deleted = await client.delete("/history/all", headers=headers)

    assert deleted.status_code == 200
    assert deleted.json() == {"status": "ok", "deleted_sessions": 1}
    remaining = await db_session.execute(select(SessionDB).where(SessionDB.id == session_id))
    assert remaining.scalars().all() == []
    remaining_answers = await db_session.execute(select(AnswerDB).where(AnswerDB.session_id == session_id))
    assert remaining_answers.scalars().all() == []
