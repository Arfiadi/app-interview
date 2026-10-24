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


def test_followup_migrations_can_roll_back_and_reapply_without_losing_data(tmp_path):
    database_path = tmp_path / "rollback.sqlite"
    database_url = f"sqlite+aiosqlite:///{database_path.as_posix()}"
    repository_root = Path(__file__).resolve().parents[2]
    environment = os.environ.copy()
    environment["DATABASE_URL"] = database_url
    environment["SECRET_KEY"] = "migration-test-only"

    def migrate(*args):
        return subprocess.run(
            [sys.executable, "-m", "alembic", "-c", "backend/alembic.ini", *args],
            cwd=repository_root,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )

    upgraded = migrate("upgrade", "head")
    assert upgraded.returncode == 0, upgraded.stdout + upgraded.stderr

    with sqlite3.connect(database_path) as connection:
        connection.execute(
            "INSERT INTO users VALUES (?, ?, ?, ?, ?, ?, ?)",
            ("user-1", "rollback-user", "rollback@example.com", "hashed", 1, "2026-01-01", "2026-01-01"),
        )

    downgraded = migrate("downgrade", "0001_initial_schema")
    assert downgraded.returncode == 0, downgraded.stdout + downgraded.stderr
    with sqlite3.connect(database_path) as connection:
        assert connection.execute("SELECT count(*) FROM users").fetchone()[0] == 1
        assert connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'usage_counters'"
        ).fetchone() is None
        columns = {row[1] for row in connection.execute("PRAGMA table_info(sessions)")}
        assert "evaluation_started_at" not in columns

    reapplied = migrate("upgrade", "head")
    assert reapplied.returncode == 0, reapplied.stdout + reapplied.stderr
    with sqlite3.connect(database_path) as connection:
        assert connection.execute("SELECT count(*) FROM users").fetchone()[0] == 1
        assert connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'usage_counters'"
        ).fetchone() is not None
        columns = {row[1] for row in connection.execute("PRAGMA table_info(sessions)")}
        assert "evaluation_started_at" in columns
