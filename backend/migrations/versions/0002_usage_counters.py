"""Add shared fixed-window counters for API usage limits.

Revision ID: 0002_usage_counters
Revises: 0001_initial_schema
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_usage_counters"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "usage_counters",
        sa.Column("subject_key", sa.String(length=80), nullable=False),
        sa.Column("action", sa.String(length=40), nullable=False),
        sa.Column("window_start", sa.DateTime(), nullable=False),
        sa.Column("used_units", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("subject_key", "action", name="pk_usage_counters"),
    )
    op.create_index("ix_usage_counters_window_start", "usage_counters", ["window_start"])


def downgrade():
    op.drop_index("ix_usage_counters_window_start", table_name="usage_counters")
    op.drop_table("usage_counters")
