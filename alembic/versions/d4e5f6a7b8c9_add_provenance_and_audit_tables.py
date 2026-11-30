"""add provenance fields, data_sources, entity_provenance, audit_log, match_status_history

Revision ID: d4e5f6a7b8c9
Revises: b7c1d2e3f4a5
Create Date: 2026-11-30 12:30:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "d4e5f6a7b8c9"
down_revision: str | Sequence[str] | None = "b7c1d2e3f4a5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _has_column(insp, table: str, column: str) -> bool:
    return any(c["name"] == column for c in insp.get_columns(table))


def _has_table(insp, table: str) -> bool:
    return table in insp.get_table_names()


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)

    for table in ("ofertas", "demandas", "matches"):
        if _has_table(insp, table):
            cols = {c["name"] for c in insp.get_columns(table)}
            with op.batch_alter_table(table) as batch_op:
                if "procedencia_tipo" not in cols:
                    batch_op.add_column(sa.Column("procedencia_tipo", sa.Text(), server_default="estimado", nullable=True))
                if "source_id" not in cols:
                    batch_op.add_column(sa.Column("source_id", sa.Integer(), nullable=True))
                if "observed_at" not in cols:
                    batch_op.add_column(sa.Column("observed_at", sa.Text(), nullable=True))
                if "model_version" not in cols:
                    batch_op.add_column(sa.Column("model_version", sa.Text(), nullable=True))

    if _has_table(insp, "matches"):
        cols = {c["name"] for c in insp.get_columns("matches")}
        with op.batch_alter_table("matches") as batch_op:
            for col in ("status_updated_at", "accepted_at", "delivered_at", "cancelled_at"):
                if col not in cols:
                    batch_op.add_column(sa.Column(col, sa.Text(), nullable=True))

    if not _has_table(insp, "data_sources"):
        op.create_table(
            "data_sources",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("source_key", sa.Text(), nullable=False, unique=True),
            sa.Column("name", sa.Text(), nullable=False),
            sa.Column("kind", sa.Text(), nullable=False, server_default="externo"),
            sa.Column("url", sa.Text(), nullable=True),
            sa.Column("metadata_json", sa.Text(), server_default="{}"),
            sa.Column("created_at", sa.Text(), server_default=sa.text("CURRENT_TIMESTAMP")),
        )

    if not _has_table(insp, "entity_provenance"):
        op.create_table(
            "entity_provenance",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("entity_type", sa.Text(), nullable=False),
            sa.Column("entity_id", sa.Integer(), nullable=False),
            sa.Column("procedencia_tipo", sa.Text(), nullable=False, server_default="estimado"),
            sa.Column("source_id", sa.Integer(), nullable=True),
            sa.Column("source_record_id", sa.Text(), nullable=True),
            sa.Column("source_url", sa.Text(), nullable=True),
            sa.Column("observed_at", sa.Text(), nullable=True),
            sa.Column("model_version", sa.Text(), nullable=True),
            sa.Column("calibration_ref", sa.Text(), nullable=True),
            sa.Column("calibration_params_json", sa.Text(), nullable=True),
            sa.Column("retrieved_at", sa.Text(), nullable=True),
            sa.Column("created_at", sa.Text(), server_default=sa.text("CURRENT_TIMESTAMP")),
        )
        op.create_index("idx_entity_provenance_entity", "entity_provenance", ["entity_type", "entity_id"])

    if not _has_table(insp, "audit_log"):
        op.create_table(
            "audit_log",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("ts", sa.Text(), server_default=sa.text("CURRENT_TIMESTAMP")),
            sa.Column("actor_id", sa.Integer(), nullable=True),
            sa.Column("actor_type", sa.Text(), nullable=True),
            sa.Column("event", sa.Text(), nullable=False),
            sa.Column("entity_type", sa.Text(), nullable=True),
            sa.Column("entity_id", sa.Integer(), nullable=True),
            sa.Column("correlation_id", sa.Text(), nullable=True),
            sa.Column("payload_json", sa.Text(), server_default="{}"),
        )
        op.create_index("idx_audit_log_entity", "audit_log", ["entity_type", "entity_id"])
        op.create_index("idx_audit_log_ts", "audit_log", ["ts"])

    if not _has_table(insp, "match_status_history"):
        op.create_table(
            "match_status_history",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("match_id", sa.Integer(), nullable=False),
            sa.Column("from_status", sa.Text(), nullable=True),
            sa.Column("to_status", sa.Text(), nullable=False),
            sa.Column("actor_id", sa.Integer(), nullable=True),
            sa.Column("correlation_id", sa.Text(), nullable=True),
            sa.Column("ts", sa.Text(), server_default=sa.text("CURRENT_TIMESTAMP")),
        )
        op.create_index("idx_match_status_history_match", "match_status_history", ["match_id", "ts"])


def downgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    for table in ("match_status_history", "audit_log", "entity_provenance", "data_sources"):
        if _has_table(insp, table):
            op.drop_table(table)
    # Column drops are intentionally conservative; leave data columns in place on downgrade.
