# Decisiones técnicas / Open Source

> Registro vivo de herramientas a incorporar. Priorizar por riesgo desbloqueado, no por moda.

## Principios

- **Monolito modular antes que microservicios**.
- **Open source operable**: cada herramienta debe tener owner, runbook y motivo claro.
- **No escalar antes de tiempo**: nada de Kafka/Spark/K8s hasta tener problema real.

## Matriz de adopción

| Estado | Herramienta | Uso | Notas |
|---|---|---|---|
| **Adoptar P0** | PostgreSQL + PostGIS | DB prod, geo real | Migrar desde SQLite; Alembic. |
| **Adoptar P0** | Alembic | Migraciones | Scaffold creado; configurar `DATABASE_URL`. |
| **Adoptar P0** | Redis | Rate limit, caché, locks | Código ya soporta `REDIS_URL`; falta dependencia/infra formal. |
| **Adoptar P1** | OSRM self-hosted | Routing fiable | Reemplazar endpoint público en prod. |
| **Adoptar P1** | MinIO / S3 compatible | Artefactos, Parquet, backups | Para exportes y despliegue. |
| **Adoptar P1** | OpenTelemetry + Prometheus + Grafana | Observabilidad | Empezar con métricas/logs básicos. |
| **Adoptar P1** | MapLibre GL JS | Mapas frontend | Para punto 3 UI. |
| **Adoptar P1** | Nominatim/Photon | Geocodificación | Cuando entren usuarios reales. |
| **Adoptar P2** | H3 | Indexación/agregación geo | Backlog existente. |
| **Adoptar P2** | DuckDB + Parquet | Analítica batch | Backlog existente. |
| **Adoptar P2** | dbt (dbt-postgres/dbt-duckdb) | Modelos analíticos | Solo con KPIs reales recurrentes. |
| **Adoptar P2** | Worker de colas (Arq/RQ/Celery) | Matching/ingestas async | Sacar `/matches/run` de HTTP. |
| **Adoptar P3** | Dagster/Prefect | Orquestación pipelines | Varias dependencias/ingestas. |
| **Adoptar P3** | Great Expectations/Soda Core | Calidad de datos | Datos externos reales. |
| **Evitar por ahora** | Kafka, Flink, Spark, K8s, microservicios, ES | — | Sobredimensionado. |

## Implementaci?n (estado actual)

- [x] Alembic configurado (`alembic/env.py`, `DATABASE_URL`).
- [x] Dependencias base: `alembic`, `redis`, `psycopg[binary]` en `requirements-dev.txt`.
- [x] PostGIS y Redis en compose (perfiles `pg`, `redis`).
- [x] Capa DB cross-db: SQLAlchemy + wrapper compat, `?`?`%s` fuera de SQLite, `RETURNING *`, PRAGMA skip, pool env.
- [x] Migraciones: baseline + `add_match_runs` + `add_token_version`; `alembic upgrade head` verificado en SQLite/Postgres. CI `test-postgres`.
- [x] `/matches/run` async/idempotente: `match_runs`, 202, `GET /runs`, modo `inline|worker`, worker `python -m src.workers.match_worker`.
- [x] Auth: `/auth/refresh`, revocaci?n por `token_version` + `/auth/logout`.
- [x] Observabilidad base: correlation ID, `LOG_FORMAT=text|json`, Sentry/Prometheus opcionales.
- [x] Frontend: OpenAPI TS schema (`npm run gen:api`), MapLibre lazy-loaded, guards rol, interceptor 401 refresh, Vitest/Playwright smoke, CI frontend-build.
- [~] Prod ops real: Sentry DSN/OTel/Prom+Grafana, Postgres gestionado SSL/backups/restore drill, secrets manager.
- [~] Piloto datos reales: `docs/PILOT_GO_NO_GO.md`.

## Notas de migraci?n

- DBs existentes con esquema ya creado: `alembic stamp <rev>` / `alembic stamp head` seg?n estado, luego `upgrade head`.
- Postgres local: `docker compose --profile pg up -d postgis` (puerto host 5434), `DATABASE_URL=postgresql+psycopg://enruta:enruta_dev@localhost:5434/enruta`.
- Worker durable: `ENRUTA_MATCH_RUN_MODE=worker` + `python -m src.workers.match_worker` (o servicio compose `worker`).

## Conectividad rural (2026-11-30)

- **Adoptar**: offline-first (cola local, sync diferido, idempotencia, procedencia `observado` con timestamp captura/sync), GPS móvil, BLE solo periféricos cercanos.
- **Evitar por ahora**: Bluetooth P2P como canal principal; dependencia de conectividad continua para operación básica.
- **Evaluar caso a caso**: SMS/LoRaWAN/satélite para mensajes críticos; ubicación tiempo real solo opt-in con consentimiento/minimización/retención.
