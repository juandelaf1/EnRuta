import json
from datetime import UTC, datetime

from src.database import get_connection
from src.matching.engine import match_all


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


def execute_match_run(run_id: int, params: dict) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE match_runs SET status = 'running', started_at = ?, error = NULL WHERE id = ?",
            (utc_now(), run_id),
        )
    try:
        df = match_all(
            max_detour_pct=float(params.get("max_detour_pct", 20)),
            max_detour_km=float(params.get("max_detour_km", 50)),
            top_k=int(params.get("top_k", 2000)),
        )
        result = {
            "matches": 0,
            "mejor_score": None,
            "co2_total_kg": 0.0,
            "message": "No se encontraron matches",
        }
        if df is not None and not df.empty:
            result = {
                "matches": int(len(df)),
                "mejor_score": float(df.iloc[0]["score"]),
                "co2_total_kg": round(float(df["ahorro_co2_kg"].sum()), 1),
            }
        with get_connection() as conn:
            conn.execute(
                "UPDATE match_runs SET status = 'done', result_json = ?, finished_at = ?, error = NULL WHERE id = ?",
                (json.dumps(result), utc_now(), run_id),
            )
    except Exception as exc:
        with get_connection() as conn:
            conn.execute(
                "UPDATE match_runs SET status = 'failed', error = ?, finished_at = ? WHERE id = ?",
                (f"{type(exc).__name__}: {exc}"[:1000], utc_now(), run_id),
            )


def claim_next_queued_run() -> dict | None:
    """Claim one queued run. Postgres uses FOR UPDATE SKIP LOCKED; SQLite uses best-effort claim."""
    from src.database import get_engine

    dialect = get_engine().dialect.name
    with get_connection() as conn:
        if dialect != "sqlite":
            row = conn.execute(
                """UPDATE match_runs
                   SET status = 'running', started_at = ?, error = NULL
                   WHERE id = (
                     SELECT id FROM match_runs WHERE status = 'queued'
                     ORDER BY id ASC FOR UPDATE SKIP LOCKED LIMIT 1
                   )
                   RETURNING *""",
                (utc_now(),),
            ).fetchone()
            return dict(row) if row else None

        row = conn.execute(
            "SELECT * FROM match_runs WHERE status = 'queued' ORDER BY id ASC LIMIT 1"
        ).fetchone()
        if not row:
            return None
        d = dict(row)
        run_id = int(d["id"])
        conn.execute(
            "UPDATE match_runs SET status = 'running', started_at = ?, error = NULL WHERE id = ? AND status = 'queued'",
            (utc_now(), run_id),
        )
        row2 = conn.execute("SELECT * FROM match_runs WHERE id = ?", (run_id,)).fetchone()
        return dict(row2) if row2 else d
