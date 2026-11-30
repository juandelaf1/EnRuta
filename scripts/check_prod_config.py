#!/usr/bin/env python3
"""Validación mínima de configuración para entorno production.

Uso:
  ENRUTA_ENV=production ENRUTA_SECRET_KEY=... ENRUTA_CORS_ORIGINS=https://app.example.com python scripts/check_prod_config.py
"""

from __future__ import annotations

import os


def main() -> int:
    env = os.getenv("ENRUTA_ENV", "").lower()
    errors: list[str] = []
    warnings: list[str] = []

    secret = os.getenv("ENRUTA_SECRET_KEY", "")
    if not secret or secret == "enruta-secret-change-in-production":
        errors.append("ENRUTA_SECRET_KEY falta o usa valor por defecto.")

    cors = [o.strip() for o in os.getenv("ENRUTA_CORS_ORIGINS", "").split(",") if o.strip()]
    if not cors or any(o == "*" for o in cors):
        errors.append("ENRUTA_CORS_ORIGINS debe ser explícito y sin '*' en producción.")

    db = os.getenv("DATABASE_URL", "")
    if not db:
        warnings.append("DATABASE_URL no definido; se usará SQLite por defecto (no recomendado en producción).")
    elif db.startswith("sqlite"):
        warnings.append("DATABASE_URL apunta a SQLite; recomendado PostgreSQL gestionado + backup/restore validados.")

    if os.getenv("ENRUTA_ENABLE_DOCS", "").lower() in {"1", "true", "yes", "on"}:
        warnings.append("ENRUTA_ENABLE_DOCS habilitado en producción; exponer solo bajo control.")

    if not os.getenv("SENTRY_DSN", "").strip():
        warnings.append("SENTRY_DSN no configurado; sin reporte de errores centralizado.")

    if os.getenv("ENRUTA_METRICS_ENABLED", "").lower() in {"1", "true", "yes", "on"}:
        warnings.append("ENRUTA_METRICS_ENABLED activo; proteger /metrics en edge.")

    if env != "production":
        warnings.append(f"ENRUTA_ENV={env!r} (este check está pensado para production).")

    for w in warnings:
        print(f"WARN: {w}")
    for e in errors:
        print(f"ERROR: {e}")

    if errors:
        print("RESULT: FAIL")
        return 1
    print("RESULT: OK (con warnings)" if warnings else "RESULT: OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())