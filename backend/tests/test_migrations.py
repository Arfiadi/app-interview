import asyncio
import os
import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import create_async_engine
from sqlmodel import SQLModel

from backend.models import db_models  # noqa: F401 - register model metadata


@pytest.mark.parametrize("existing_schema", [False, True], ids=["fresh", "legacy"])
def test_initial_migration_creates_or_adopts_schema(tmp_path, existing_schema):
    database_path = tmp_path / "migration.sqlite"
    database_url = f"sqlite+aiosqlite:///{database_path.as_posix()}"

    if existing_schema:
        async def create_legacy_schema():
            engine = create_async_engine(database_url)
            async with engine.begin() as connection:
                await connection.run_sync(SQLModel.metadata.create_all)
            await engine.dispose()

        asyncio.run(create_legacy_schema())

    repository_root = Path(__file__).resolve().parents[2]
    environment = os.environ.copy()
    environment["DATABASE_URL"] = database_url
    environment["SECRET_KEY"] = "migration-test-only"
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "-c", "backend/alembic.ini", "upgrade", "head"],
        cwd=repository_root,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert "0001_initial_schema" in result.stdout + result.stderr
