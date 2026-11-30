"""add match status timestamps

Revision ID: e4f5a6b7c8d9
Revises: d3e4f5a6b7c8
Create Date: 2026-11-30 20:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "e4f5a6b7c8d9"
down_revision: Union[str, Sequence[str], None] = "d3e4f5a6b7c8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("matches") as batch_op:
        batch_op.add_column(sa.Column("status_updated_at", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("accepted_at", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("delivered_at", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("cancelled_at", sa.Text(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("matches") as batch_op:
        batch_op.drop_column("cancelled_at")
        batch_op.drop_column("delivered_at")
        batch_op.drop_column("accepted_at")
        batch_op.drop_column("status_updated_at")