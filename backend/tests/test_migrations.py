import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.parametrize("existing_schema", [False, True], ids=["fresh", "legacy"])
def test_initial_migration_creates_or_adopts_schema(tmp_path, existing_schema):
    database_path = tmp_path / "migration.sqlite"
    database_url = f"sqlite+aiosqlite:///{database_path.as_posix()}"

    repository_root = Path(__file__).resolve().parents[2]
    environment = os.environ.copy()
    environment["DATABASE_URL"] = database_url
    environment["SECRET_KEY"] = "migration-test-only"

    if existing_schema:
        baseline = subprocess.run(
            [
                sys.executable,
                "-m",
                "alembic",
                "-c",
                "backend/alembic.ini",
                "upgrade",
                "0001_initial_schema",
            ],
            cwd=repository_root,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )
        assert baseline.returncode == 0, baseline.stdout + baseline.stderr
        with sqlite3.connect(database_path) as connection:
            connection.execute("DROP TABLE alembic_version")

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
