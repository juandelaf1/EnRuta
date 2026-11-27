"""Exportación SQLite -> Parquet y consultas analíticas con DuckDB.

Uso:
    python -m src.analytics.export --out data/analytics
    python -m src.analytics.export --query "SELECT COUNT(*) FROM matches"

Dependencias opcionales: duckdb, pyarrow (ver requirements.txt).
"""
from __future__ import annotations

import argparse
from pathlib import Path

from src.database import DB_PATH, get_connection

TABLES = ["productores", "transportistas", "ofertas", "demandas", "matches", "provincias"]


def export_parquet(out_dir: str | Path = "data/analytics", tables: list[str] | None = None) -> list[Path]:
    """Exporta tablas SQLite a Parquet. Requiere pyarrow."""
    try:
        import pandas as pd  # noqa: F401
        import pyarrow as pa  # noqa: F401
        import pyarrow.parquet as pq
    except Exception as exc:
        raise RuntimeError("export_parquet requiere pyarrow (pip install pyarrow)") from exc

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    with get_connection() as conn:
        for table in (tables or TABLES):
            try:
                df = pd.read_sql_query(f"SELECT * FROM {table}", conn.raw)  # noqa: S608 - table name from allowlist
            except Exception:
                continue
            path = out / f"{table}.parquet"
            pq.write_table(pa.Table.from_pandas(df, preserve_index=False), path)
            written.append(path)
    return written


def query_duckdb(sql: str, parquet_dir: str | Path = "data/analytics"):
    """Ejecuta SQL analítica con DuckDB sobre Parquet exportados. Requiere duckdb."""
    try:
        import duckdb
    except Exception as exc:
        raise RuntimeError("query_duckdb requiere duckdb (pip install duckdb)") from exc

    con = duckdb.connect(database=":memory:")
    base = Path(parquet_dir)
    for p in base.glob("*.parquet"):
        con.execute(f"CREATE VIEW {p.stem} AS SELECT * FROM read_parquet('{p.as_posix()}')")  # noqa: S608
    return con.execute(sql).fetchdf()


def main():
    parser = argparse.ArgumentParser(description="Export/analytics EnRuta (DuckDB+Parquet)")
    parser.add_argument("--out", default="data/analytics", help="Directorio Parquet de salida")
    parser.add_argument("--query", help="SQL a ejecutar sobre Parquet (requiere export previo)")
    args = parser.parse_args()

    if args.query:
        df = query_duckdb(args.query, args.out)
        print(df.to_string(index=False))
        return

    written = export_parquet(args.out)
    print(f"[analytics] DB: {DB_PATH}")
    for p in written:
        print(f"  - {p}")


if __name__ == "__main__":
    main()
