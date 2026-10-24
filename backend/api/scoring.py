from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field, ConfigDict
import asyncio
import uuid
import logging
from datetime import datetime, timedelta, timezone
from sqlalchemy import and_, or_, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

# Services & Helpers
from backend.services.evaluation_rubric import RUBRIC_VERSION
from backend.services.llm_feedback import EvaluationUnavailable, evaluate_answer, evaluation_to_markdown
from backend.core.database import get_session
from backend.core.deps import get_current_user
from backend.models.db_models import UserDB, SessionDB, AnswerDB, EvaluationDB
from backend.core.config import settings
from backend.core.observability import request_id_context
from backend.services.usage_limiter import consume_usage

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
        db_answer.submitted_at = datetime.now(timezone.utc)
    else:
        db.add(AnswerDB(
            session_id=session_uuid,
            question_index=req.question_index,
            user_answer=req.answer,
            submitted_at=datetime.now(timezone.utc),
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

    db_result = await db.execute(select(SessionDB).where(SessionDB.id == session_uuid))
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
    now = datetime.now(timezone.utc)
    stale_before = now - timedelta(minutes=settings.EVALUATION_CLAIM_TTL_MINUTES)
    claim_started_at = db_session.evaluation_started_at
    if claim_started_at is not None and claim_started_at.tzinfo is None:
        claim_started_at = claim_started_at.replace(tzinfo=timezone.utc)
    stale_claim = (
        db_session.status == "evaluating"
        and (claim_started_at is None or claim_started_at < stale_before)
    )
    if db_session.status == "evaluating" and not stale_claim:
        raise HTTPException(
            status_code=409,
            detail="Evaluasi sedang berjalan. Coba lagi sebentar.",
            headers={"Retry-After": "30"},
        )
    if db_session.status != "active" and not stale_claim:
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

    claim_started_at = now
    claim_result = await db.execute(
        update(SessionDB)
        .where(
            SessionDB.id == session_uuid,
            SessionDB.user_id == current_user.id,
            or_(
                SessionDB.status == "active",
                and_(
                    SessionDB.status == "evaluating",
                    or_(
                        SessionDB.evaluation_started_at.is_(None),
                        SessionDB.evaluation_started_at < stale_before,
                    ),
                ),
            ),
        )
        .values(status="evaluating", evaluation_started_at=claim_started_at)
        .execution_options(synchronize_session=False)
    )
    await db.commit()
    if claim_result.rowcount != 1:
        raise HTTPException(
            status_code=409,
            detail="Evaluasi sedang berjalan atau sesi sudah berubah. Coba lagi.",
            headers={"Retry-After": "30"},
        )
    db_session.status = "evaluating"
    db_session.evaluation_started_at = claim_started_at

    user_allowed = await consume_usage(
        db,
        subject_key=f"user:{current_user.id}",
        action="evaluation_questions",
        limit=settings.DAILY_EVALUATION_QUESTIONS_PER_USER,
        units=len(db_session.questions),
        window="day",
        commit=False,
    )
    global_allowed = user_allowed and await consume_usage(
        db,
        subject_key="global",
        action="evaluation_questions",
        limit=settings.GLOBAL_DAILY_EVALUATION_QUESTIONS,
        units=len(db_session.questions),
        window="day",
        commit=False,
    )
    if not user_allowed or not global_allowed:
        await db.rollback()
        db_session.status = "active"
        db_session.evaluation_started_at = None
        await db.commit()
        raise HTTPException(
            status_code=429,
            detail=(
                "Batas evaluasi akun hari ini tercapai. Coba lagi besok."
                if not user_allowed
                else "Batas penggunaan evaluasi layanan hari ini tercapai. Coba lagi besok."
            ),
            headers={"Retry-After": "86400"},
        )
    await db.commit()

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
        outcomes = await asyncio.gather(
            *(evaluate_one(index, question) for index, question in enumerate(db_session.questions)),
            return_exceptions=True,
        )
        failure = next((item for item in outcomes if isinstance(item, BaseException)), None)
        if failure:
            raise failure
        results = outcomes
    except EvaluationUnavailable as exc:
        db_session.status = "active"
        db_session.evaluation_started_at = None
        await db.commit()
        logger.warning(
            "evaluation_failed request_id=%s rubric_version=%s error_type=%s",
            request_id_context.get(),
            RUBRIC_VERSION,
            type(exc).__name__,
        )
        raise HTTPException(
            status_code=502,
            detail="Evaluasi AI belum tersedia. Jawaban Anda tersimpan; silakan coba lagi.",
        )
    except Exception as exc:
        db_session.status = "active"
        db_session.evaluation_started_at = None
        await db.commit()
        logger.error(
            "evaluation_failed request_id=%s rubric_version=%s error_type=%s",
            request_id_context.get(),
            RUBRIC_VERSION,
            type(exc).__name__,
        )
        raise HTTPException(status_code=500, detail="Evaluasi gagal. Jawaban Anda tetap tersimpan.")

    overall = round(sum(item["score"] for item in results) / len(results), 1) if results else 0.0
    db_eval = EvaluationDB(
        session_id=session_uuid,
        overall_score=overall,
        per_question_results=results,
        evaluated_at=datetime.now(timezone.utc),
    )
    db.add(db_eval)
    db_session.status = "completed"
    db_session.evaluation_started_at = None
    db_session.completed_at = datetime.now(timezone.utc)
    await db.commit()
    logger.info(
        "evaluation_complete request_id=%s rubric_version=%s question_count=%s",
        request_id_context.get(),
        RUBRIC_VERSION,
        len(results),
    )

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
