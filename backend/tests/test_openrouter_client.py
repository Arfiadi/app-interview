import logging
from unittest.mock import Mock, patch

from backend.core.observability import request_id_context
from backend.services.openrouter_client import ask_openrouter


def test_provider_logs_usage_and_latency_without_prompt_or_response(caplog):
    session = Mock()
    response = Mock(status_code=200)
    response.json.return_value = {
        "choices": [{"message": {"content": "private generated text"}}],
        "usage": {"prompt_tokens": 12, "completion_tokens": 7, "total_tokens": 19, "cost": 0.00042},
    }
    session.post.return_value = response
    request_token = request_id_context.set("request-123")
    try:
        with patch("backend.services.openrouter_client.get_session", return_value=session):
            with caplog.at_level(logging.INFO, logger="backend.services.openrouter_client"):
                result = ask_openrouter("test/model", [{"role": "user", "content": "private answer text"}])
    finally:
        request_id_context.reset(request_token)

    assert result == "private generated text"
    assert "request_id=request-123" in caplog.text
    assert "duration_ms=" in caplog.text
    assert "prompt_tokens=12" in caplog.text
    assert "completion_tokens=7" in caplog.text
    assert "cost_usd=0.00042" in caplog.text
    assert "private answer text" not in caplog.text
    assert "private generated text" not in caplog.text
    session.close.assert_called_once()
