#!/usr/bin/env python3
"""Backup simple de la BD EnRuta.

SQLite: copia consistente usando sqlite3 backup API.
Postgres: imprime comando pg_dump recomendado (no ejecuta sin confirmación explícita).
"""

from __future__ import annotations

import argparse
import os
import re
import sqlite3
from datetime import UTC, datetime
from pathlib import Path


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--output", help="Ruta de salida (.db para sqlite, .dump para postgres)")
    p.add_argument("--execute-pg", action="store_true", help="Ejecutar pg_dump (requiere pg_dump en PATH)")
    args = p.parse_args()

    db_url = os.getenv("DATABASE_URL", "sqlite:///./data/enruta.db")
    ts = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")

    if db_url.startswith("sqlite"):
        # sqlite:///path or sqlite:////abs
        db_path = db_url.replace("sqlite:///", "", 1)
        db_path = db_path.lstrip("/") if os.name != "nt" else db_path
        # handle sqlite:///C:/... on windows
        if os.name == "nt" and re.match(r"^[A-Za-z]:", db_path.lstrip("/")):
            db_path = db_path.lstrip("/")
        src = Path(db_path)
        if not src.exists():
            print(f"ERROR: DB not found: {src}")
            return 1
        out = Path(args.output) if args.output else src.with_name(f"{src.stem}-backup-{ts}{src.suffix}")
        out.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(src) as src_conn, sqlite3.connect(out) as dst_conn:
            src_conn.backup(dst_conn)
        print(f"OK: sqlite backup -> {out}")
        return 0

    out = args.output or f"enruta-backup-{ts}.dump"
    cmd = ["pg_dump", "--format=custom", f"--file={out}", db_url]
    print("Postgres backup command:")
    print(" ".join(cmd))
    if args.execute_pg:
        import subprocess
        r = subprocess.run(cmd, check=False)
        return r.returncode
    print("Use --execute-pg to run it, or execute manually with credentials managed securely.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())