"""Store application timestamps as timezone-aware UTC values.

Revision ID: 0004_timezone_aware_timestamps
Revises: 0003_evaluation_claim
"""
from alembic import op
import sqlalchemy as sa


revision = "0004_timezone_aware_timestamps"
down_revision = "0003_evaluation_claim"
branch_labels = None
depends_on = None


TIMESTAMP_COLUMNS = {
    "users": ("created_at", "updated_at"),
    "sessions": ("created_at", "completed_at", "evaluation_started_at"),
    "answers": ("submitted_at",),
    "evaluations": ("evaluated_at",),
    "usage_counters": ("window_start", "updated_at"),
}


def _alter_timestamps(*, timezone_aware: bool) -> None:
    if op.get_bind().dialect.name != "postgresql":
        return

    for table, columns in TIMESTAMP_COLUMNS.items():
        for column in columns:
            op.alter_column(
                table,
                column,
                existing_type=sa.DateTime(timezone=not timezone_aware),
                type_=sa.DateTime(timezone=timezone_aware),
                postgresql_using=f'"{column}" AT TIME ZONE \'UTC\'',
            )


def upgrade():
    # Existing naive values were written with datetime.utcnow(), so interpret them as UTC.
    _alter_timestamps(timezone_aware=True)


def downgrade():
    _alter_timestamps(timezone_aware=False)
