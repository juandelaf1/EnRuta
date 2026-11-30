#!/usr/bin/env python3
"""Limpieza/retención MVP (dry-run por defecto).

No borra datos sin --apply. Ajustar TTLs a política legal/operativa.
"""

from __future__ import annotations

import argparse
from datetime import UTC, datetime, timedelta

from src.database import get_connection


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--apply", action="store_true", help="Aplicar borrados/anonimizaciones")
    p.add_argument("--audit-days", type=int, default=180)
    p.add_argument("--match-history-days", type=int, default=365)
    args = p.parse_args()

    now = datetime.now(UTC)
    audit_cutoff = (now - timedelta(days=args.audit_days)).isoformat()
    mh_cutoff = (now - timedelta(days=args.match_history_days)).isoformat()

    with get_connection() as conn:
        audit_n = conn.execute("SELECT COUNT(*) FROM audit_log WHERE ts < ?", (audit_cutoff,)).fetchone()[0]
        mh_n = conn.execute("SELECT COUNT(*) FROM match_status_history WHERE ts < ?", (mh_cutoff,)).fetchone()[0]
        print(f"audit_log older than {args.audit_days}d: {audit_n}")
        print(f"match_status_history older than {args.match_history_days}d: {mh_n}")
        if args.apply:
            conn.execute("DELETE FROM audit_log WHERE ts < ?", (audit_cutoff,))
            conn.execute("DELETE FROM match_status_history WHERE ts < ?", (mh_cutoff,))
            print("APPLIED")
        else:
            print("DRY-RUN (use --apply)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())