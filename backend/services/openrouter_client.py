import os
import requests
import logging
import time
from dotenv import load_dotenv
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from backend.core.observability import request_id_context

load_dotenv()

# --- PERBAIKAN PENTING ---
# Gunakan URL endpoint yang benar (tanpa /chat/completions di BASE_URL agar fleksibel)
# atau pastikan strukturnya tepat.
# Dokumentasi OpenRouter: https://openrouter.ai/api/v1/chat/completions
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
BASE_URL = "https://openrouter.ai/api/v1/chat/completions" 

HEADERS = {
    "Authorization": f"Bearer {OPENROUTER_API_KEY}",
    "Content-Type": "application/json",
    # Header tambahan yang disarankan OpenRouter
    "HTTP-Referer": "http://localhost:3005", 
    "X-Title": "InterviewCoach Local"
}

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def get_session():
    session = requests.Session()
    retries = Retry(
        total=3,
        backoff_factor=1,
        status_forcelist=[500, 502, 503, 504],
        allowed_methods=["POST"]
    )
    adapter = HTTPAdapter(max_retries=retries)
    session.mount("https://", adapter)
    return session

def ask_openrouter(model: str, messages: list, temperature: float = 0.7):
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": 1000, # Tambahkan limit token agar aman
    }
    
    session = get_session()
    started_at = time.perf_counter()

    try:
        response = session.post(BASE_URL, json=payload, headers=HEADERS, timeout=45)
        duration_ms = (time.perf_counter() - started_at) * 1000
        # Debugging: Cek respon jika error
        if response.status_code != 200:
            logger.warning(
                "llm_provider_failed request_id=%s provider=openrouter model=%s status_code=%s duration_ms=%.1f",
                request_id_context.get(),
                model,
                response.status_code,
                duration_ms,
            )
            return None

        response.raise_for_status()
        data = response.json()
        
        if "choices" in data and len(data["choices"]) > 0:
            usage = data.get("usage") if isinstance(data.get("usage"), dict) else {}
            cost = usage.get("cost")
            if isinstance(cost, bool) or not isinstance(cost, (int, float)):
                cost = None
            logger.info(
                "llm_provider_complete request_id=%s provider=openrouter model=%s duration_ms=%.1f prompt_tokens=%s completion_tokens=%s total_tokens=%s cost_usd=%s",
                request_id_context.get(),
                model,
                duration_ms,
                usage.get("prompt_tokens"),
                usage.get("completion_tokens"),
                usage.get("total_tokens"),
                cost,
            )
            return data["choices"][0]["message"]["content"]
        else:
            logger.warning(
                "llm_provider_empty request_id=%s provider=openrouter model=%s duration_ms=%.1f",
                request_id_context.get(),
                model,
                duration_ms,
            )
            return None

    except Exception as exc:
        duration_ms = (time.perf_counter() - started_at) * 1000
        logger.error(
            "llm_provider_error request_id=%s provider=openrouter model=%s error_type=%s duration_ms=%.1f",
            request_id_context.get(),
            model,
            type(exc).__name__,
            duration_ms,
        )
        return None
    finally:
        session.close()

import asyncio

async def ask_openrouter_async(model: str, messages: list, temperature: float = 0.7):
    """
    Asynchronous wrapper for ask_openrouter running in a separate thread.
    """
    return await asyncio.to_thread(ask_openrouter, model, messages, temperature)

