"""add match_runs

Revision ID: 8b9934988ee8
Revises: 877b9ab886ed
Create Date: 2026-11-27 14:20:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "8b9934988ee8"
down_revision: Union[str, Sequence[str], None] = "877b9ab886ed"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "match_runs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("status", sa.Text(), nullable=False, server_default="queued"),
        sa.Column("scope", sa.Text(), nullable=False, server_default="global"),
        sa.Column("created_by", sa.Integer()),
        sa.Column("idempotency_key", sa.Text()),
        sa.Column("params_json", sa.Text(), server_default="{}"),
        sa.Column("result_json", sa.Text()),
        sa.Column("error", sa.Text()),
        sa.Column("created_at", sa.Text(), server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("started_at", sa.Text()),
        sa.Column("finished_at", sa.Text()),
    )
    op.create_index("idx_match_runs_status_created", "match_runs", ["status", "created_at"])
    op.create_index("idx_match_runs_idempotency", "match_runs", ["idempotency_key"])


def downgrade() -> None:
    op.drop_index("idx_match_runs_idempotency", table_name="match_runs")
    op.drop_index("idx_match_runs_status_created", table_name="match_runs")
    op.drop_table("match_runs")
