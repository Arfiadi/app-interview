import sys
import os
import logging
import time
import uuid

# Menambahkan root directory ke sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from backend.core.database import get_session, init_db
from backend.core.observability import request_id_context

load_dotenv()

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()


    yield

# 1. IMPORT ROUTER AUTH DI SINI
from backend.api import interview, scoring, history, auth, analytics

app = FastAPI(title="AI Interview Backend", version="1.0", lifespan=lifespan)
logger = logging.getLogger(__name__)


@app.middleware("http")
async def observe_request(request, call_next):
    try:
        request_id = str(uuid.UUID(request.headers.get("X-Request-ID", "")))
    except ValueError:
        request_id = str(uuid.uuid4())

    context_token = request_id_context.set(request_id)
    started_at = time.perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        response.headers["X-Request-ID"] = request_id
        return response
    finally:
        route = request.scope.get("route")
        route_path = getattr(route, "path", "unmatched")
        duration_ms = (time.perf_counter() - started_at) * 1000
        logger.info(
            "http_request_complete request_id=%s method=%s route=%s status_code=%s duration_ms=%.1f",
            request_id,
            request.method,
            route_path,
            status_code,
            duration_ms,
        )
        request_id_context.reset(context_token)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:3001",
        "http://localhost:3005",
        "https://*.vercel.app",
        "https://app-interview.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 2. DAFTARKAN ROUTER AUTH
app.include_router(auth.router, prefix="/auth", tags=["auth"])

# Router lainnya
app.include_router(interview.router, prefix="/interview", tags=["interview"])
app.include_router(scoring.router, prefix="/scoring", tags=["scoring"])
app.include_router(history.router, prefix="/history", tags=["history"])
app.include_router(analytics.router, prefix="/analytics", tags=["analytics"])

@app.get("/")
def root():
    return {"message": "AI Interview Backend is running 🚀"}

@app.get("/health")
def health_check():
    """Liveness check: the application process is responding."""
    return {"status": "healthy", "version": app.version}

@app.get("/health/ready")
async def readiness_check(db: AsyncSession = Depends(get_session)):
    """Readiness check: the application can reach its database."""
    try:
        await db.execute(text("SELECT 1"))
    except Exception as exc:
        logger.warning("readiness_check_failed error_type=%s", type(exc).__name__)
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    return {"status": "ready"}
