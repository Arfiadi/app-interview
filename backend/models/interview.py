from pydantic import BaseModel, Field, ConfigDict
from typing import List

# --- Request Schemas ---

class InterviewStartRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    job_role: str = Field(min_length=2, max_length=100)
    experience_level: str = Field(min_length=2, max_length=60)
    industry: str = Field(min_length=2, max_length=100)
    num_questions: int = Field(default=5, ge=1, le=10)

class AnswerSubmitRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    session_id: str = Field(min_length=36, max_length=36)
    question_index: int = Field(ge=0)
    answer: str = Field(min_length=1, max_length=6000)

class EvaluateRequest(BaseModel):
    session_id: str = Field(min_length=36, max_length=36)

# --- Response Schemas (Opsional, untuk dokumentasi API yang lebih baik) ---
class InterviewSessionResponse(BaseModel):
    session_id: str
    questions: List[str]
