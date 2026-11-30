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


def enqueue_match_run(
    *,
    created_by: int | None,
    scope: str = "global",
    idempotency_key: str | None = None,
    params: dict | None = None,
    background_tasks=None,
    debounce_seconds: int = 60,
) -> dict:
    """Enqueue a match run idempotently. Reuses recent queued/running run in same scope."""
    import os

    params = params or {"max_detour_pct": 20, "max_detour_km": 50, "top_k": 2000}
    scope = (scope or "global").strip() or "global"
    idempotency_key = (idempotency_key or "").strip() or None
    now = utc_now()
    stale_seconds = int(os.getenv("ENRUTA_MATCH_RUN_STALE_SECONDS", "300"))
    with get_connection() as conn:
        def _is_fresh(row) -> bool:
            d = dict(row)
            if d.get("status") != "running":
                return True
            started = d.get("started_at") or d.get("created_at")
            if not started:
                return False
            try:
                dt = datetime.fromisoformat(str(started).replace("Z", "+00:00"))
                age = (datetime.now(UTC) - dt).total_seconds()
                return age < stale_seconds
            except Exception:
                return False

        def _owner_matches(row) -> bool:
            if created_by is None:
                return True
            return dict(row).get("created_by") == created_by

        if idempotency_key:
            rows = conn.execute(
                """SELECT * FROM match_runs
                   WHERE idempotency_key = ? AND status IN ('queued','running','done')
                   ORDER BY id DESC LIMIT 5""",
                (idempotency_key,),
            ).fetchall()
        else:
            rows = conn.execute(
                """SELECT * FROM match_runs
                   WHERE scope = ? AND status IN ('queued','running')
                   ORDER BY id DESC LIMIT 5""",
                (scope,),
            ).fetchall()

        for existing in rows:
            if _is_fresh(existing):
                if _owner_matches(existing):
                    return dict(existing)
            else:
                conn.execute(
                    "UPDATE match_runs SET status='failed', error='stale_running', finished_at=? WHERE id=? AND status IN ('queued','running')",
                    (now, dict(existing)["id"]),
                )

        row = conn.execute(
            """INSERT INTO match_runs (status, scope, created_by, idempotency_key, params_json, created_at)
               VALUES ('queued', ?, ?, ?, ?, ?) RETURNING *""",
            (scope, created_by, idempotency_key, json.dumps(params), now),
        ).fetchone()
        run = dict(row)

    mode = os.getenv("ENRUTA_MATCH_RUN_MODE", "inline").strip().lower()
    if mode != "worker":
        if background_tasks is not None:
            background_tasks.add_task(execute_match_run, int(run["id"]), params)
        else:
            execute_match_run(int(run["id"]), params)
    return run
