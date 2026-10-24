"""Add recoverable evaluation claims to interview sessions.

Revision ID: 0003_evaluation_claim
Revises: 0002_usage_counters
"""
from alembic import op
import sqlalchemy as sa

revision = "0003_evaluation_claim"
down_revision = "0002_usage_counters"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("sessions", sa.Column("evaluation_started_at", sa.DateTime(), nullable=True))


def downgrade():
    op.drop_column("sessions", "evaluation_started_at")
