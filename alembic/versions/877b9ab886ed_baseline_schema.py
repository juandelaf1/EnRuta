"""baseline schema

Revision ID: 877b9ab886ed
Revises:
Create Date: 2026-11-27 13:27:34.104066
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "877b9ab886ed"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "provincias",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nombre", sa.Text(), nullable=False),
        sa.Column("codigo", sa.Text(), nullable=False, unique=True),
        sa.Column("comunidad", sa.Text(), nullable=False),
    )
    op.create_table(
        "municipios",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nombre", sa.Text(), nullable=False),
        sa.Column("provincia_id", sa.Integer(), nullable=False),
        sa.Column("codigo_ine", sa.Text(), nullable=False, server_default=""),
        sa.Column("lat", sa.Float()),
        sa.Column("lon", sa.Float()),
        sa.Column("poblacion_2024", sa.Integer(), server_default="0"),
    )
    op.create_table(
        "transportistas",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("nombre", sa.Text()),
        sa.Column("localidad", sa.Text()),
        sa.Column("provincia_id", sa.Integer()),
        sa.Column("licencia", sa.Text()),
        sa.Column("capacidad_kg", sa.Integer(), server_default="0"),
        sa.Column("lat", sa.Float()),
        sa.Column("lon", sa.Float()),
    )
    op.create_table(
        "productores",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("nombre", sa.Text()),
        sa.Column("tipo", sa.Text()),
        sa.Column("localidad", sa.Text()),
        sa.Column("provincia_id", sa.Integer()),
        sa.Column("lat", sa.Float()),
        sa.Column("lon", sa.Float()),
    )
    op.create_table(
        "ofertas",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("transportista_id", sa.Integer(), nullable=False),
        sa.Column("origen_localidad", sa.Text()),
        sa.Column("origen_lat", sa.Float()),
        sa.Column("origen_lon", sa.Float()),
        sa.Column("destino_localidad", sa.Text()),
        sa.Column("destino_lat", sa.Float()),
        sa.Column("destino_lon", sa.Float()),
        sa.Column("fecha", sa.Text()),
        sa.Column("capacidad_disponible_kg", sa.Float()),
        sa.Column("precio_sugerido", sa.Float()),
        sa.Column("activa", sa.Integer(), server_default="1"),
    )
    op.create_table(
        "demandas",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("productor_id", sa.Integer(), nullable=False),
        sa.Column("origen_localidad", sa.Text()),
        sa.Column("origen_lat", sa.Float()),
        sa.Column("origen_lon", sa.Float()),
        sa.Column("destino_localidad", sa.Text()),
        sa.Column("destino_lat", sa.Float()),
        sa.Column("destino_lon", sa.Float()),
        sa.Column("kg", sa.Float()),
        sa.Column("producto", sa.Text()),
        sa.Column("urgente", sa.Integer(), server_default="0"),
        sa.Column("activa", sa.Integer(), server_default="1"),
    )
    op.create_table(
        "usuarios",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("email", sa.Text(), nullable=False, unique=True),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("nombre", sa.Text(), nullable=False),
        sa.Column("telefono", sa.Text(), server_default=""),
        sa.Column("provincia_id", sa.Integer(), server_default="0"),
        sa.Column("tipo", sa.Text(), server_default="transportista"),
        sa.Column("created_at", sa.Text(), server_default=sa.text("CURRENT_TIMESTAMP")),
    )
    op.create_table(
        "reportes_climaticos",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("usuario_id", sa.Integer(), nullable=False),
        sa.Column("lat", sa.Float(), nullable=False),
        sa.Column("lon", sa.Float(), nullable=False),
        sa.Column("temperatura_c", sa.Float()),
        sa.Column("precipitacion_mm_h", sa.Float()),
        sa.Column("viento_kmh", sa.Float()),
        sa.Column("visibilidad_km", sa.Float()),
        sa.Column("estado", sa.Text(), nullable=False, server_default="pendiente"),
        sa.Column("alerta", sa.Text(), server_default="verde"),
        sa.Column("nota", sa.Text(), server_default=""),
        sa.Column("created_at", sa.Text(), server_default=sa.text("CURRENT_TIMESTAMP")),
    )
    op.create_table(
        "matches",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("oferta_id", sa.Integer()),
        sa.Column("demanda_id", sa.Integer()),
        sa.Column("ahorro_estimado", sa.Float()),
        sa.Column("co2_evitado_kg", sa.Float()),
        sa.Column("score", sa.Float(), server_default="0"),
        sa.Column("estado", sa.Text(), server_default="pendiente"),
        sa.Column("fecha_match", sa.Text(), server_default=sa.text("CURRENT_TIMESTAMP")),
    )


def downgrade() -> None:
    for table in [
        "matches",
        "reportes_climaticos",
        "usuarios",
        "demandas",
        "ofertas",
        "productores",
        "transportistas",
        "municipios",
        "provincias",
    ]:
        op.drop_table(table)