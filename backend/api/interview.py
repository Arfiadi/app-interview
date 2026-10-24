from fastapi import APIRouter, HTTPException, Depends
import uuid
import logging
from sqlalchemy.ext.asyncio import AsyncSession

# Import dari layer Services, Core, Models, dan Deps
from backend.models.interview import InterviewStartRequest
from backend.models.db_models import SessionDB, UserDB
from backend.services.llm_question_generator import generate_questions
from backend.core.database import get_session
from backend.core.deps import get_current_user
from backend.core.config import settings
from backend.services.usage_limiter import consume_usage

router = APIRouter()
logger = logging.getLogger(__name__)

@router.post("/generate")
async def generate_interview(
    req: InterviewStartRequest,
    current_user: UserDB = Depends(get_current_user),
    db: AsyncSession = Depends(get_session)
):
    user_allowed = await consume_usage(
        db,
        subject_key=f"user:{current_user.id}",
        action="interview_generation",
        limit=settings.DAILY_INTERVIEW_SESSIONS_PER_USER,
        window="day",
        commit=False,
    )
    global_allowed = user_allowed and await consume_usage(
        db,
        subject_key="global",
        action="interview_generation",
        limit=settings.GLOBAL_DAILY_INTERVIEW_SESSIONS,
        window="day",
        commit=False,
    )
    if not user_allowed or not global_allowed:
        await db.rollback()
        too_many_users = not user_allowed
        raise HTTPException(
            status_code=429,
            detail=(
                "Batas pembuatan sesi akun hari ini tercapai. Coba lagi besok."
                if too_many_users
                else "Batas penggunaan harian layanan tercapai. Coba lagi besok."
            ),
            headers={"Retry-After": "86400"},
        )
    await db.commit()

    try:
        # 1. Generate Pertanyaan via Service
        questions = await generate_questions(
            req.job_role,
            req.experience_level,
            req.industry,
            req.num_questions
        )
        
        # Rubric-based scoring does not require an LLM-generated reference answer.
        ideal_answers = [""] * len(questions)
        
        # 3. Create Session in PostgreSQL
        session_id = str(uuid.uuid4())
        db_session = SessionDB(
            id=uuid.UUID(session_id),
            user_id=current_user.id,
            job_role=req.job_role,
            experience_level=req.experience_level,
            industry=req.industry,
            num_questions=req.num_questions,
            questions=questions,
            ideal_answers=ideal_answers,
            status="active"
        )
        db.add(db_session)
        await db.commit()
        
        return {"session_id": session_id, "questions": questions}
    except Exception as e:
        await db.rollback()
        logger.exception("Interview generation failed")
        raise HTTPException(status_code=500, detail="Gagal membuat sesi wawancara.")
