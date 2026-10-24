"""Create the initial schema or safely adopt the legacy create_all schema.

Revision ID: 0001_initial_schema
Revises:
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None

TABLES = {"users", "sessions", "answers", "evaluations"}
REQUIRED_COLUMNS = {
    "users": {"id", "username", "email", "hashed_password", "is_active", "created_at", "updated_at"},
    "sessions": {"id", "user_id", "job_role", "experience_level", "industry", "num_questions", "questions", "ideal_answers", "status", "created_at", "completed_at"},
    "answers": {"id", "session_id", "question_index", "user_answer", "submitted_at"},
    "evaluations": {"id", "session_id", "overall_score", "per_question_results", "evaluated_at"},
}


def _has_unique_column(inspector, table_name, column_name):
    constraints = inspector.get_unique_constraints(table_name)
    indexes = inspector.get_indexes(table_name)
    return any(item.get("column_names") == [column_name] for item in constraints) or any(
        item.get("unique") and item.get("column_names") == [column_name] for item in indexes
    )


def _validate_legacy_schema(inspector):
    for table_name, expected in REQUIRED_COLUMNS.items():
        actual = {column["name"] for column in inspector.get_columns(table_name)}
        missing = expected - actual
        if missing:
            raise RuntimeError(
                f"Cannot adopt legacy table {table_name}; missing columns: {', '.join(sorted(missing))}"
            )
    for table_name, column_name in (
        ("users", "username"),
        ("users", "email"),
        ("evaluations", "session_id"),
    ):
        if not _has_unique_column(inspector, table_name, column_name):
            raise RuntimeError(f"Cannot adopt legacy schema; {table_name}.{column_name} must be unique")


def upgrade():
    connection = op.get_bind()
    inspector = sa.inspect(connection)
    existing_tables = TABLES & set(inspector.get_table_names())

    if existing_tables:
        if existing_tables != TABLES:
            missing = TABLES - existing_tables
            raise RuntimeError(
                f"Cannot adopt a partial legacy schema; missing tables: {', '.join(sorted(missing))}"
            )
        _validate_legacy_schema(inspector)
        return

    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("username", sa.String(), nullable=False),
        sa.Column("email", sa.String(), nullable=False),
        sa.Column("hashed_password", sa.String(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_users_id", "users", ["id"])
    op.create_index("ix_users_username", "users", ["username"], unique=True)
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "sessions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("job_role", sa.String(), nullable=False),
        sa.Column("experience_level", sa.String(), nullable=False),
        sa.Column("industry", sa.String(), nullable=False),
        sa.Column("num_questions", sa.Integer(), nullable=False),
        sa.Column("questions", sa.JSON(), nullable=False),
        sa.Column("ideal_answers", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_sessions_id", "sessions", ["id"])
    op.create_index("ix_sessions_user_id", "sessions", ["user_id"])

    op.create_table(
        "answers",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("question_index", sa.Integer(), nullable=False),
        sa.Column("user_answer", sa.String(), nullable=False),
        sa.Column("submitted_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["sessions.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_answers_id", "answers", ["id"])
    op.create_index("ix_answers_session_id", "answers", ["session_id"])

    op.create_table(
        "evaluations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("overall_score", sa.Float(), nullable=False),
        sa.Column("per_question_results", sa.JSON(), nullable=False),
        sa.Column("evaluated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["sessions.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_evaluations_id", "evaluations", ["id"])
    op.create_index("ix_evaluations_session_id", "evaluations", ["session_id"], unique=True)


def downgrade():
    # This baseline may have adopted an existing production database; never drop its data.
    pass
