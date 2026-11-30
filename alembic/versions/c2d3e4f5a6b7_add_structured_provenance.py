"""add structured provenance fields

Revision ID: c2d3e4f5a6b7
Revises: b7c1d2e3f4a5
Create Date: 2026-11-30 12:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "c2d3e4f5a6b7"
down_revision: Union[str, Sequence[str], None] = "b7c1d2e3f4a5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_TABLES = ("ofertas", "demandas", "matches")


def upgrade() -> None:
    for table in _TABLES:
        with op.batch_alter_table(table) as batch_op:
            batch_op.add_column(sa.Column("procedencia_tipo", sa.Text(), server_default="estimado", nullable=True))
            batch_op.add_column(sa.Column("source_id", sa.Integer(), nullable=True))
            batch_op.add_column(sa.Column("observed_at", sa.Text(), nullable=True))
            batch_op.add_column(sa.Column("model_version", sa.Text(), nullable=True))


def downgrade() -> None:
    for table in _TABLES:
        with op.batch_alter_table(table) as batch_op:
            batch_op.drop_column("model_version")
            batch_op.drop_column("observed_at")
            batch_op.drop_column("source_id")
            batch_op.drop_column("procedencia_tipo")