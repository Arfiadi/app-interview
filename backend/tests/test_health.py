import uuid

import pytest

from backend.core.database import get_session
from backend.main import app


@pytest.mark.asyncio
async def test_liveness_does_not_depend_on_database(client):
    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "version": app.version}


@pytest.mark.asyncio
async def test_readiness_checks_database_and_returns_request_id(client):
    request_id = str(uuid.uuid4())

    response = await client.get("/health/ready", headers={"X-Request-ID": request_id})

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}
    assert response.headers["X-Request-ID"] == request_id


@pytest.mark.asyncio
async def test_readiness_returns_service_unavailable_when_database_fails(client, monkeypatch):
    class UnavailableDatabase:
        async def execute(self, _statement):
            raise RuntimeError("connection refused")

    async def unavailable_session():
        yield UnavailableDatabase()

    monkeypatch.setitem(app.dependency_overrides, get_session, unavailable_session)

    response = await client.get("/health/ready")

    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}
    uuid.UUID(response.headers["X-Request-ID"])
