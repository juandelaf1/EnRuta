import logging
import os
import time

from src.config import configure_logging
from src.database import init_db
from src.matching.jobs import claim_next_queued_run, execute_match_run

logger = logging.getLogger(__name__)


def _run_once() -> bool:
    run = claim_next_queued_run()
    if not run:
        return False
    run_id = int(run["id"])
    params_raw = run.get("params_json") or "{}"
    if isinstance(params_raw, str):
        import json

        try:
            params = json.loads(params_raw)
        except Exception:
            params = {}
    else:
        params = dict(params_raw)
    logger.info("Ejecutando match_run %s", run_id)
    execute_match_run(run_id, params)
    logger.info("Finalizado match_run %s", run_id)
    return True


def main() -> None:
    configure_logging()
    init_db()
    poll_seconds = float(os.getenv("ENRUTA_MATCH_WORKER_POLL_SECONDS", "5"))
    once = os.getenv("ENRUTA_MATCH_WORKER_ONCE", "").lower() in {"1", "true", "yes"}
    logger.info("match_worker iniciado (poll=%ss, once=%s)", poll_seconds, once)
    while True:
        try:
            worked = _run_once()
        except Exception:
            logger.exception("Error en match_worker")
            worked = False
        if once:
            break
        if not worked:
            time.sleep(poll_seconds)


if __name__ == "__main__":
    main()
