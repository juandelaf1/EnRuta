#!/usr/bin/env python3
"""Restore simple de BD EnRuta.

ATENCIÓN: operación destructiva. Detener el servicio antes de restaurar.

SQLite: reemplaza el archivo DB por el backup (copia segura).
Postgres: imprime comando pg_restore recomendado.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
from pathlib import Path


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True, help="Archivo backup (.db/.dump)")
    p.add_argument("--execute-pg", action="store_true", help="Ejecutar pg_restore")
    p.add_argument("--yes", action="store_true", help="Confirmar operación destructiva")
    args = p.parse_args()

    if not args.yes:
        print("ERROR: añade --yes para confirmar restore destructivo (servicio debe estar detenido).")
        return 2

    db_url = os.getenv("DATABASE_URL", "sqlite:///./data/enruta.db")
    src = Path(args.input)
    if not src.exists():
        print(f"ERROR: backup not found: {src}")
        return 1

    if db_url.startswith("sqlite"):
        db_path = db_url.replace("sqlite:///", "", 1)
        if os.name == "nt" and len(db_path) > 2 and db_path[0] == "/" and db_path[2] == ":":
            db_path = db_path.lstrip("/")
        dst = Path(db_path)
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dst.exists():
            pre = dst.with_name(dst.stem + ".pre-restore" + dst.suffix)
            shutil.copy2(dst, pre)
            print(f"Pre-restore copy: {pre}")
        shutil.copy2(src, dst)
        print(f"OK: sqlite restored {src} -> {dst}")
        return 0

    cmd = ["pg_restore", "--clean", "--if-exists", f"--dbname={db_url}", str(src)]
    print("Postgres restore command:")
    print(" ".join(cmd))
    if args.execute_pg:
        return subprocess.run(cmd, check=False).returncode
    print("Use --execute-pg to run it.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())