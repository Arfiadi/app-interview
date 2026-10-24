from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field, ConfigDict
import asyncio
import uuid
import logging
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

# Services & Helpers
from backend.services.evaluation_rubric import RUBRIC_VERSION
from backend.services.llm_feedback import EvaluationUnavailable, evaluate_answer, evaluation_to_markdown
from backend.core.database import get_session
from backend.core.deps import get_current_user
from backend.models.db_models import UserDB, SessionDB, AnswerDB, EvaluationDB

router = APIRouter()
logger = logging.getLogger(__name__)

# --- Request Models ---
class AnswerSubmitRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    session_id: str = Field(min_length=36, max_length=36)
    question_index: int = Field(ge=0)
    answer: str = Field(min_length=1, max_length=6000)

class EvaluateRequest(BaseModel):
    session_id: str = Field(min_length=36, max_length=36)

# --- Endpoints ---

@router.post("/submit")
async def submit_answer(
    req: AnswerSubmitRequest,
    current_user: UserDB = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    try:
        session_uuid = uuid.UUID(req.session_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid session_id format")

    result = await db.execute(select(SessionDB).where(SessionDB.id == session_uuid))
    db_session = result.scalars().first()
    if not db_session:
        raise HTTPException(status_code=404, detail="Session not found")
    if db_session.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    if db_session.status != "active":
        raise HTTPException(status_code=409, detail="Session is no longer accepting answers")
    if req.question_index >= len(db_session.questions):
        raise HTTPException(status_code=400, detail="Invalid question index")

    answer_result = await db.execute(
        select(AnswerDB).where(
            AnswerDB.session_id == session_uuid,
            AnswerDB.question_index == req.question_index,
        )
    )
    db_answer = answer_result.scalars().first()
    if db_answer:
        db_answer.user_answer = req.answer
        db_answer.submitted_at = datetime.utcnow()
    else:
        db.add(AnswerDB(
            session_id=session_uuid,
            question_index=req.question_index,
            user_answer=req.answer,
            submitted_at=datetime.utcnow(),
        ))

    await db.commit()

    return {"status": "ok", "saved": True}

@router.post("/evaluate")
async def evaluate_session(
    req: EvaluateRequest,
    current_user: UserDB = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    try:
        session_uuid = uuid.UUID(req.session_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid session_id format")

    # PostgreSQL holds this row lock through evaluation, so concurrent retries
    # observe the completed result instead of spending again on the provider.
    db_result = await db.execute(
        select(SessionDB).where(SessionDB.id == session_uuid).with_for_update()
    )
    db_session = db_result.scalars().first()
    if not db_session:
        raise HTTPException(status_code=404, detail="Session not found")
    if db_session.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    evaluation_result = await db.execute(
        select(EvaluationDB).where(EvaluationDB.session_id == session_uuid)
    )
    existing_evaluation = evaluation_result.scalars().first()
    if db_session.status == "completed" and existing_evaluation:
        return {
            "session_id": str(db_session.id),
            "overall_score": existing_evaluation.overall_score,
            "results": existing_evaluation.per_question_results,
            "meta": {
                "job_role": db_session.job_role,
                "experience_level": db_session.experience_level,
                "industry": db_session.industry,
            },
        }
    if db_session.status != "active":
        raise HTTPException(status_code=409, detail="Session cannot be evaluated in its current state")

    answers_result = await db.execute(
        select(AnswerDB).where(AnswerDB.session_id == session_uuid)
    )
    answer_map = {answer.question_index: answer.user_answer for answer in answers_result.scalars().all()}
    missing = [index + 1 for index in range(len(db_session.questions)) if not answer_map.get(index, "").strip()]
    if missing:
        raise HTTPException(
            status_code=409,
            detail={"message": "Semua pertanyaan harus dijawab sebelum evaluasi.", "missing_questions": missing},
        )

    semaphore = asyncio.Semaphore(3)

    async def evaluate_one(index: int, question: str) -> dict:
        async with semaphore:
            assessment = await evaluate_answer(
                question=question,
                user_answer=answer_map[index],
                role=db_session.job_role,
                exp=db_session.experience_level,
                industry=db_session.industry,
            )
        assessment["evidence"] = [
            quote for quote in assessment["evidence"] if quote in answer_map[index]
        ]
        return {
            "question": question,
            "user_answer": answer_map[index],
            "score": assessment["score"],
            "rubric_scores": assessment["scores"],
            "evidence": assessment["evidence"],
            "strengths": assessment["strengths"],
            "improvements": assessment["improvements"],
            "rewritten_answer": assessment["rewritten_answer"],
            "feedback": evaluation_to_markdown(assessment),
            "rubric_version": RUBRIC_VERSION,
        }

    try:
        results = await asyncio.gather(
            *(evaluate_one(index, question) for index, question in enumerate(db_session.questions))
        )
    except EvaluationUnavailable as exc:
        logger.warning("Evaluation provider failed for session %s: %s", session_uuid, exc)
        raise HTTPException(
            status_code=502,
            detail="Evaluasi AI belum tersedia. Jawaban Anda tersimpan; silakan coba lagi.",
        )

    overall = round(sum(item["score"] for item in results) / len(results), 1) if results else 0.0
    db_eval = EvaluationDB(
        session_id=session_uuid,
        overall_score=overall,
        per_question_results=results,
        evaluated_at=datetime.utcnow(),
    )
    db.add(db_eval)
    db_session.status = "completed"
    db_session.completed_at = datetime.utcnow()
    await db.commit()

    return {
        "session_id": req.session_id,
        "overall_score": overall,
        "results": results,
        "meta": {
            "job_role": db_session.job_role,
            "experience_level": db_session.experience_level,
            "industry": db_session.industry,
        },
    }
