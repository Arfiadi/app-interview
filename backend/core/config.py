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
