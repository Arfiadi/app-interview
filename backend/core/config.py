import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    PROJECT_NAME: str = "AI Interview Coach"
    VERSION: str = "1.0.0"
    
    # Security Config
    SECRET_KEY: str = os.getenv("SECRET_KEY", "")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours

    # Abuse and cost guardrails; units are requests or evaluated questions.
    LOGIN_ATTEMPTS_PER_IP_PER_MINUTE: int = int(os.getenv("LOGIN_ATTEMPTS_PER_IP_PER_MINUTE", "100"))
    LOGIN_ATTEMPTS_PER_IDENTITY_IP_PER_15_MINUTES: int = int(
        os.getenv("LOGIN_ATTEMPTS_PER_IDENTITY_IP_PER_15_MINUTES", "5")
    )
    DAILY_INTERVIEW_SESSIONS_PER_USER: int = int(os.getenv("DAILY_INTERVIEW_SESSIONS_PER_USER", "5"))
    DAILY_EVALUATION_QUESTIONS_PER_USER: int = int(os.getenv("DAILY_EVALUATION_QUESTIONS_PER_USER", "50"))
    GLOBAL_DAILY_INTERVIEW_SESSIONS: int = int(os.getenv("GLOBAL_DAILY_INTERVIEW_SESSIONS", "100"))
    GLOBAL_DAILY_EVALUATION_QUESTIONS: int = int(os.getenv("GLOBAL_DAILY_EVALUATION_QUESTIONS", "500"))
    EVALUATION_CLAIM_TTL_MINUTES: int = int(os.getenv("EVALUATION_CLAIM_TTL_MINUTES", "30"))
    
    # API Keys
    OPENROUTER_API_KEY: str = os.getenv("OPENROUTER_API_KEY")
    
    # AI Config
    LLM_MODEL: str = os.getenv("LLM_MODEL", "deepseek/deepseek-chat")
    
    # Database Config
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", 
        "postgresql+asyncpg://interview_user:interview_password@localhost:5432/interview_db"
    )
    
    # Paths (Direktori Absolut agar aman dijalankan dari mana saja)
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    DATA_DIR = os.path.join(BASE_DIR, "data")
    TEMPLATE_DIR = os.path.join(DATA_DIR, "prompt_templates")

settings = Settings()

if not settings.SECRET_KEY:
    raise RuntimeError("SECRET_KEY must be configured before starting the backend")

if min(
    settings.LOGIN_ATTEMPTS_PER_IP_PER_MINUTE,
    settings.LOGIN_ATTEMPTS_PER_IDENTITY_IP_PER_15_MINUTES,
    settings.DAILY_INTERVIEW_SESSIONS_PER_USER,
    settings.DAILY_EVALUATION_QUESTIONS_PER_USER,
    settings.GLOBAL_DAILY_INTERVIEW_SESSIONS,
    settings.GLOBAL_DAILY_EVALUATION_QUESTIONS,
    settings.EVALUATION_CLAIM_TTL_MINUTES,
) < 1:
    raise RuntimeError("Usage limits must be positive integers")
