from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Any

import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.engine import Connection, Engine

from src.config import DATABASE_URL, DB_PATH

_engine: Engine | None = None

SCHEMA_SQLITE = """
CREATE TABLE IF NOT EXISTS provincias (
    id INTEGER PRIMARY KEY, nombre TEXT NOT NULL,
    codigo TEXT UNIQUE NOT NULL, comunidad TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS municipios (
    id INTEGER PRIMARY KEY, nombre TEXT NOT NULL,
    provincia_id INTEGER NOT NULL, codigo_ine TEXT NOT NULL DEFAULT '',
    lat REAL, lon REAL, poblacion_2024 INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS transportistas (
    id INTEGER PRIMARY KEY AUTOINCREMENT, nombre TEXT,
    localidad TEXT, provincia_id INTEGER, licencia TEXT,
    capacidad_kg INTEGER DEFAULT 0, lat REAL, lon REAL
);
CREATE TABLE IF NOT EXISTS productores (
    id INTEGER PRIMARY KEY AUTOINCREMENT, nombre TEXT,
    tipo TEXT, localidad TEXT, provincia_id INTEGER,
    lat REAL, lon REAL
);
CREATE TABLE IF NOT EXISTS ofertas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    transportista_id INTEGER NOT NULL,
    origen_localidad TEXT, origen_lat REAL, origen_lon REAL,
    destino_localidad TEXT, destino_lat REAL, destino_lon REAL,
    fecha TEXT, capacidad_disponible_kg REAL,
    precio_sugerido REAL, activa INTEGER DEFAULT 1,
    procedencia_tipo TEXT DEFAULT 'estimado',
    source_id INTEGER,
    observed_at TEXT,
    model_version TEXT
);
CREATE TABLE IF NOT EXISTS demandas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    productor_id INTEGER NOT NULL,
    origen_localidad TEXT, origen_lat REAL, origen_lon REAL,
    destino_localidad TEXT, destino_lat REAL, destino_lon REAL,
    kg REAL, producto TEXT, urgente INTEGER DEFAULT 0,
    activa INTEGER DEFAULT 1,
    procedencia_tipo TEXT DEFAULT 'estimado',
    source_id INTEGER,
    observed_at TEXT,
    model_version TEXT
);
CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL, nombre TEXT NOT NULL,
    telefono TEXT DEFAULT '', provincia_id INTEGER DEFAULT 0,
    tipo TEXT DEFAULT 'transportista',
    token_version INTEGER DEFAULT 0,
    created_at TEXT DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS reportes_climaticos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER NOT NULL, lat REAL NOT NULL, lon REAL NOT NULL,
    temperatura_c REAL, precipitacion_mm_h REAL,
    viento_kmh REAL, visibilidad_km REAL,
    estado TEXT NOT NULL DEFAULT 'pendiente',
    alerta TEXT DEFAULT 'verde', nota TEXT DEFAULT '',
    created_at TEXT DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS matches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    oferta_id INTEGER, demanda_id INTEGER,
    ahorro_estimado REAL, co2_evitado_kg REAL,
    score REAL DEFAULT 0, estado TEXT DEFAULT 'pendiente',
    fecha_match TEXT DEFAULT (datetime('now')),
    procedencia_tipo TEXT DEFAULT 'estimado',
    source_id INTEGER,
    observed_at TEXT,
    model_version TEXT,
    status_updated_at TEXT,
    accepted_at TEXT,
    delivered_at TEXT,
    cancelled_at TEXT
);
CREATE TABLE IF NOT EXISTS match_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    status TEXT NOT NULL DEFAULT 'queued',
    scope TEXT NOT NULL DEFAULT 'global',
    created_by INTEGER,
    idempotency_key TEXT,
    params_json TEXT DEFAULT '{}',
    result_json TEXT,
    error TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    started_at TEXT,
    finished_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_match_runs_status_created ON match_runs(status, created_at);
CREATE INDEX IF NOT EXISTS idx_match_runs_idempotency ON match_runs(idempotency_key);
CREATE TABLE IF NOT EXISTS data_sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_key TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    kind TEXT NOT NULL DEFAULT 'externo',
    url TEXT,
    metadata_json TEXT DEFAULT '{}',
    created_at TEXT DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS entity_provenance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type TEXT NOT NULL,
    entity_id INTEGER NOT NULL,
    procedencia_tipo TEXT NOT NULL DEFAULT 'estimado',
    source_id INTEGER,
    source_record_id TEXT,
    source_url TEXT,
    observed_at TEXT,
    model_version TEXT,
    calibration_ref TEXT,
    calibration_params_json TEXT,
    retrieved_at TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_entity_provenance_entity ON entity_provenance(entity_type, entity_id);
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT DEFAULT (datetime('now')),
    actor_id INTEGER,
    actor_type TEXT,
    event TEXT NOT NULL,
    entity_type TEXT,
    entity_id INTEGER,
    correlation_id TEXT,
    payload_json TEXT DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS idx_audit_log_entity ON audit_log(entity_type, entity_id);
CREATE INDEX IF NOT EXISTS idx_audit_log_ts ON audit_log(ts);
CREATE TABLE IF NOT EXISTS match_status_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    match_id INTEGER NOT NULL,
    from_status TEXT,
    to_status TEXT NOT NULL,
    actor_id INTEGER,
    correlation_id TEXT,
    ts TEXT DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_match_status_history_match ON match_status_history(match_id, ts);
"""


def get_database_url() -> str:
    return os.getenv("DATABASE_URL", DATABASE_URL)


def is_sqlite(url: str | None = None) -> bool:
    return (url or get_database_url()).startswith("sqlite")


def get_engine() -> Engine:
    global _engine
    url = get_database_url()
    if _engine is not None and getattr(_engine, "_enruta_url", None) == url:
        return _engine
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    kwargs: dict[str, Any] = {"future": True, "pool_pre_ping": True, "connect_args": connect_args}
    if not url.startswith("sqlite"):
        kwargs["pool_size"] = int(os.getenv("ENRUTA_DB_POOL_SIZE", "5"))
        kwargs["max_overflow"] = int(os.getenv("ENRUTA_DB_MAX_OVERFLOW", "10"))
        kwargs["pool_timeout"] = int(os.getenv("ENRUTA_DB_POOL_TIMEOUT", "30"))
        kwargs["pool_recycle"] = int(os.getenv("ENRUTA_DB_POOL_RECYCLE", "1800"))
    _engine = create_engine(url, **kwargs)
    _engine._enruta_url = url  # type: ignore[attr-defined]
    return _engine


class RowCompat:
    """Row compatible con dict(row), row['col'] y row[0]."""

    def __init__(self, mapping: dict[str, Any], values: tuple[Any, ...]):
        self._mapping = mapping
        self._values = values

    def __getitem__(self, key):
        if isinstance(key, int):
            return self._values[key]
        return self._mapping[key]

    def __iter__(self):
        return iter(self._mapping)

    def keys(self):
        return self._mapping.keys()

    def items(self):
        return self._mapping.items()

    def values(self):
        return self._mapping.values()

    def get(self, key, default=None):
        return self._mapping.get(key, default)

    def __repr__(self):
        return repr(self._mapping)

    @property
    def mapping(self):
        return self._mapping


class ResultCompat:
    def __init__(self, result):
        self._result = result

    def fetchone(self):
        row = self._result.fetchone()
        if row is None:
            return None
        return RowCompat(dict(row._mapping), tuple(row))

    def fetchall(self):
        rows = self._result.fetchall()
        return [RowCompat(dict(r._mapping), tuple(r)) for r in rows]

    @property
    def rowcount(self):
        return self._result.rowcount


def _convert_qmark(sql: str, dialect_name: str) -> str:
    if dialect_name == "sqlite":
        return sql
    # Conversión simple ? -> %s para drivers postgres (psycopg).
    return sql.replace("?", "%s")


class DBConnWrapper:
    """Compat wrapper: soporta API tipo sqlite3 usada en el código actual."""

    def __init__(self, conn: Connection):
        self._conn = conn
        self.dialect_name = conn.dialect.name

    def execute(self, sql: str, params: Any = None):
        sql = _convert_qmark(sql, self.dialect_name)
        result = self._conn.exec_driver_sql(sql, params or ())
        return ResultCompat(result)

    def executemany(self, sql: str, seq_of_params):
        seq = list(seq_of_params)
        if not seq:
            return None
        sql = _convert_qmark(sql, self.dialect_name)
        result = None
        for params in seq:
            result = self._conn.exec_driver_sql(sql, params)
        return result

    def executescript(self, sql_script: str):
        for stmt in [s.strip() for s in sql_script.split(";") if s.strip()]:
            upper = stmt.upper()
            if self.dialect_name != "sqlite" and upper.startswith("PRAGMA"):
                continue
            stmt = _convert_qmark(stmt, self.dialect_name)
            self._conn.exec_driver_sql(stmt)
        return None

    def commit(self):
        # Con engine.begin() el commit ocurre al salir del contexto.
        return None

    def rollback(self):
        if self._conn.in_transaction():
            self._conn.rollback()

    def close(self):
        self._conn.close()

    @property
    def raw(self) -> Connection:
        return self._conn


@contextmanager
def get_connection():
    engine = get_engine()
    with engine.begin() as conn:
        if is_sqlite(str(engine.url)):
            conn.exec_driver_sql("PRAGMA journal_mode=WAL")
            conn.exec_driver_sql("PRAGMA foreign_keys=ON")
        wrapper = DBConnWrapper(conn)
        yield wrapper



def _ensure_column(conn: DBConnWrapper, table: str, column: str, ddl_sqlite: str, ddl_pg: str) -> None:
    try:
        if conn.dialect_name == "sqlite":
            cols = [r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()]
            if column not in cols:
                conn.execute(ddl_sqlite)
        else:
            conn.execute(ddl_pg)
    except Exception:
        pass

def init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with get_connection() as conn:
        if is_sqlite():
            conn.executescript(SCHEMA_SQLITE)
        else:
            # Baseline mínimo para Postgres; migraciones Alembic deben tomar control.
            conn.executescript(SCHEMA_SQLITE.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "SERIAL PRIMARY KEY").replace("datetime('now')", "CURRENT_TIMESTAMP"))

        _ensure_column(
            conn,
            "usuarios",
            "token_version",
            "ALTER TABLE usuarios ADD COLUMN token_version INTEGER DEFAULT 0",
            "ALTER TABLE usuarios ADD COLUMN IF NOT EXISTS token_version INTEGER DEFAULT 0",
        )
        for table, default_tipo in (("ofertas", "estimado"), ("demandas", "estimado"), ("matches", "estimado")):
            _ensure_column(conn, table, "procedencia_tipo", f"ALTER TABLE {table} ADD COLUMN procedencia_tipo TEXT DEFAULT '{default_tipo}'", f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS procedencia_tipo TEXT DEFAULT '{default_tipo}'")
            _ensure_column(conn, table, "source_id", f"ALTER TABLE {table} ADD COLUMN source_id INTEGER", f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS source_id INTEGER")
            _ensure_column(conn, table, "observed_at", f"ALTER TABLE {table} ADD COLUMN observed_at TEXT", f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS observed_at TEXT")
            _ensure_column(conn, table, "model_version", f"ALTER TABLE {table} ADD COLUMN model_version TEXT", f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS model_version TEXT")
        for col in ("status_updated_at","accepted_at","delivered_at","cancelled_at"):
            _ensure_column(conn, "matches", col, f"ALTER TABLE matches ADD COLUMN {col} TEXT", f"ALTER TABLE matches ADD COLUMN IF NOT EXISTS {col} TEXT")


def write_df(df: pd.DataFrame, table: str, if_exists: str = "replace") -> None:
    engine = get_engine()
    df.to_sql(table, engine, if_exists=if_exists, index=False)


def read_sql(query: str, params=None) -> pd.DataFrame:
    engine = get_engine()
    query = _convert_qmark(query, engine.dialect.name)
    with engine.connect() as conn:
        return pd.read_sql_query(query, conn, params=params)