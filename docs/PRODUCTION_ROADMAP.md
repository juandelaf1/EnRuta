# EnRuta — Roadmap de producción

> Objetivo: llevar EnRuta de MVP/demo a un despliegue **seguro, observable, reproducible y operable** en producción, sin perder el doble modo estratégico: producto autónomo vendible + módulo acoplable a Poolar (L1).
>
> Fuente: auditoría técnica 2026-11-27 + `docs/VISION_Y_BACKLOG.md` + `docs/CONTRATO_LOGISTICO_POOLAR.md`.

## Principios

- **No romper el contrato L1** (`/matches/evaluate`, `contract_version`, procedencia).
- **Separar demo/simulación de operación real**; ningún seed destructivo en prod.
- **Prod por defecto segura**: secretos obligatorios, CORS explícito, mínimos privilegios, observabilidad.
- **Cambios incrementales y verificables**: cada ítem con criterio de aceptación y test/smoke.

## Estado inicial (2026-11-27)

- API FastAPI + SQLite + Dash; CI mínima (`pytest -q`, docker build).
- Contrato L1 avanzado en EnRuta; pendiente normalización procedencia cross-campo y adaptador Poolar.
- Riesgos principales: gestión de secretos/config, ciclo de vida DB SQLite, operaciones globales/destructivas, abuso/rate limit, resiliencia dependencias externas, observabilidad, hardening contenedor.

## Fase 0 — Decisiones de plataforma (bloqueante)

- [ ] **P0.0** Definir target de producción: cloud/proveedor, dominio, TLS/edge, secret manager, Postgres gestionado, Redis gestionado (si aplica), almacenamiento logs/auditoría.
  - Aceptación: ADR corto en `docs/` con decisiones y responsables.
- [ ] **P0.1** Definir modelo de datos real vs demo: entornos, migración, seed demo aislado, política de backup/restore/RPO-RTO.
  - Aceptación: runbook de entorno + política de backup.

## Fase 1 — Seguridad y configuración (P0)

- [~] **P1.1** Secretos/config estricta en arranque (parcial).
  - [x] Exigir `ENRUTA_SECRET_KEY` fuerte fuera de test; falla en prod con default.
  - [x] `ENRUTA_CORS_ORIGINS` no puede ser `*` en prod.
  - [ ] Validar config con esquema centralizado (pydantic-settings o equivalente).
  - Aceptación: arranque falla con config inválida en prod; tests de config.
  - Código: `src/api/main.py`, `src/api/auth.py`, `src/config.py`, `.env.example`, compose.
- [~] **P1.2** Endurecer auth (parcial).
  - [ ] Reducir TTL JWT; evaluar refresh/revocación; añadir `iss/aud/jti` si aplica.
  - [x] `EmailStr`, política de password (min 8), límites de longitud, `tipo` como literal.
  - [x] Rate limit en `/auth/register` y `/auth/login`.
  - [ ] Auditoría de eventos auth / lockout por intentos.
  - Aceptación: tests de auth/rate limit; no regresión en login/register.
  - Código: `src/api/auth.py`, `src/api/routes/auth.py`, `src/api/models.py`.
- [~] **P1.3** CORS, docs y headers (parcial).
  - [x] CORS `*` bloqueado en prod; docs deshabilitables por `ENRUTA_ENABLE_DOCS`.
  - [ ] `allow_methods/headers` mínimos; TrustedHost/proxy headers hardening completo.
  - [ ] Revisar HSTS/proxy headers/trusted hosts en edge.
  - Aceptación: smoke test de headers/CORS/docs en prod profile.
  - Código: `src/api/main.py`.
- [~] **P1.4** Validación de entrada (parcial).
  - [x] Rangos lat/lon, kg, capacidad, precio, top_k, límites básicos.
  - [ ] Fechas tipadas/formato ISO; normalizar enums en todos los contratos.
  - [x] Límite superior en `GET /weather/reportes*`.
  - Aceptación: tests de validación 422 para inputs inválidos.
  - Código: `src/api/models.py`, rutas API.
- [~] **P1.5** Rate limiting global (parcial).
  - [x] Cobertura en auth, escrituras principales y evaluate.
  - [ ] Redis como dependencia/extra soportada oficialmente; docs de despliegue multi-instancia.
  - [ ] Keying por usuario/IP real detrás de proxy confiable.
  - Aceptación: tests de 429; configuración por entorno.
  - Código: `src/api/rate_limit.py`, rutas, `requirements*.txt`.

## Fase 2 — Datos y persistencia (P0)

- [~] **P2.1** Ciclo de vida DB (parcial).
  - [x] Esquema inicializado en `init_db()`; no en cada conexión.
  - [x] `get_connection()` como context manager con commit/rollback/close.
  - [ ] Pool/migración a Postgres para prod; SQLAlchemy/Alembic.
  - Aceptación: sin leaks en tests; `get_connection` no recrea esquema por request.
  - Código: `src/database.py`, rutas, matching, pipeline.
- [ ] **P2.2** Migración a Postgres para prod.
  - Abstraer acceso DB (SQLAlchemy/SQLModel/psycopg) o capa equivalente.
  - Alembic para migraciones; esquema versionado.
  - Mantener SQLite solo para dev/test local si se decide.
  - Aceptación: `docker-compose.prod.yml` funcional con Postgres; migraciones aplican limpio.
- [ ] **P2.3** Modelo de procedencia y auditoría persistida.
  - Añadir campos de procedencia/fuente/model_version/timestamps donde aplique.
  - Corregir semántica `ahorro_estimado` vs `extra_km`/nombres.
  - Auditoría append-only con rotación/envío; no bloquear request por fallo de auditoría.
  - Aceptación: contrato L1 mantiene compatibilidad o versiona cambio.
- [ ] **P2.4** Backup/restore.
  - Backups automáticos, cifrado, retención, prueba de restore.
  - Runbook en `docs/`.
  - Aceptación: restore probado en entorno staging.

## Fase 3 — Dominio y fiabilidad (P0/P1)

- [~] **P3.1** Proteger `/matches/run` (parcial).
  - [x] Gated por `ENRUTA_ENABLE_MATCH_RUN` (default off en prod) y admin.
  - [x] Delete de pendientes acotado a IDs activos recomputados (mejora incremental).
  - [ ] Job async/idempotente, dedup por corrida, sin operación global en endpoint HTTP.
  - Aceptación: usuario normal no puede borrar/recalcular globalmente; test authZ.
  - Código: `src/api/routes/matches.py`, `src/matching/engine.py`.
- [ ] **P3.2** Matching escalable.
  - Prefiltrado espacial; batch inserts; transacciones; ejecución async/cola.
  - Versionar scoring y documentar heurísticas.
  - Aceptación: benchmark con dataset objetivo; resultados deterministas.
- [ ] **P3.3** Resiliencia OSRM/SkyCast/INE.
  - Timeouts configurables, retries con jitter, circuit breaker, caché.
  - No depender de OSRM público en prod; proveedor propio/gestionado.
  - Fallbacks explícitos con procedencia y métricas.
  - Aceptación: tests de fallo/degradación; dashboard/metrics de dependencia.
  - Código: `src/geo/engine.py`, `src/weather/client.py`, `src/ingestors/ine.py`.
- [ ] **P3.4** Separar demo/simulación.
  - Pipeline destructivo solo bajo flag explícita de entorno dev/demo.
  - Dataset demo etiquetado; nunca sobreescribir datos reales.
  - Aceptación: guardas en CI/tests; comando seguro por defecto.

## Fase 4 — Observabilidad y operación (P1)

- [~] **P4.1** Logging estructurado (parcial).
  - [x] `LOG_LEVEL` cableado y `configure_logging()` base.
  - [ ] JSON logs, correlation/request IDs en todos los logs, sin secretos/PII.
  - Aceptación: logs parseables en entorno local/docker.
- [ ] **P4.2** Métricas y tracing.
  - Prometheus/OpenTelemetry: latencia, errores, 429, dependencias externas, matches, DB.
  - Sentry/error reporting.
  - Aceptación: endpoint `/metrics` o exporter; alertas básicas.
- [ ] **P4.3** Health/readiness/liveness.
  - `/health` liveness simple; `/ready` 503 en fallo y checks de dependencias críticas.
  - Docker/K8s probes alineadas.
  - Aceptación: compose/k8s manifests usan probes correctas.
  - Código: `src/api/main.py`, compose.

## Fase 5 — Contenedores, CI/CD y calidad (P1)

- [~] **P5.1** Hardening Docker (parcial).
  - [x] `.dockerignore`, usuario no-root, sin `data/` mutable, proxy headers configurables.
  - [x] Healthcheck a `/ready`, `no-new-privileges` en prod.
  - [ ] Pin por digest, gunicorn/workers/timeouts según carga, scan imagen.
  - Aceptación: imagen escaneada, corre non-root, smoke test.
  - Código: `Dockerfile`, compose, `.dockerignore`.
- [~] **P5.2** CI completa (parcial).
  - [x] Ruff lint, pytest+coverage gate, build Docker, pip-audit (no bloqueante por ahora).
  - [ ] mypy/pyright, secret scan, container scan, push imagen con tag inmutable.
  - Aceptación: PR bloqueada por quality gates.
  - Código: `.github/workflows/*`.
- [ ] **P5.3** CD / release.
  - Entornos dev/staging/prod; migraciones controladas; rollback.
  - Smoke tests post-deploy.
  - Aceptación: runbook de release y rollback.
- [ ] **P5.4** Gestión de dependencias.
  - Lock/constraints reproducible; separar runtime/dev.
  - Renovate/Dependabot.
  - Aceptación: build reproducible.

## Fase 6 — Producto/datos reales (P1/P2, go/no-go)

- [ ] **P6.1** Ingesta de actores/ofertas reales (MAPA/MITMA/partners/carga operativa).
- [ ] **P6.2** Modelo de permisos multi-tenant/organización según modo autónomo o acoplado.
- [ ] **P6.3** Dashboard operativo: quitar `debug=True`, auth/SSO, corregir bugs, optimizar consultas.
  - Código: `src/dashboard.py`.
- [ ] **P6.4** Capa analítica DuckDB/Parquet y geo real GeoPandas/Shapely/H3 según backlog.
- [ ] **P6.5** Normalizar procedencia cross-campo y espejo contrato en SkyCast; adaptador Poolar.

## Quick wins (pueden hacerse ya)

- [x] Añadir `.dockerignore`.
- [x] Hacer `/ready` devolver 503 en fallo y sanitizar detalle.
- [x] Añadir límites/cotas a endpoints de listado/reportes.
- [x] Corregir bug `ahorro/co2` en `src/dashboard.py` y desactivar `debug=True` por defecto fuera de dev.
- [x] Añadir `ENRUTA_ENABLE_DOCS` / protección de docs en prod.
- [x] Añadir tests para auth rate limit, authZ `/matches/run`, validación y bounds.
- [x] Documentar variables de entorno principales en `.env.example` (seguir completando).

## Criterio de “production ready” (mínimo)

- [ ] Sin secretos default; config validada; CORS/docs seguros.
- [ ] Postgres + migraciones + backups probados.
- [ ] AuthZ/rate limit/validación endurecida.
- [ ] `/matches/run` no es operación global insegura.
- [ ] Observabilidad básica: logs estructurados, métricas, alertas, error tracking.
- [ ] CI con quality gates; imagen hardened; deploy reproducible con rollback.
- [ ] Prueba de carga/smoke en staging; runbooks de operación/incidentes.

## Actualizaci?n Fase 5 (2026-11-27)

- **Auditor?a completa**: ver `docs/PHASE5_PRODUCTION_HARDENING_AUDIT.md`.
- **Seguridad/visibilidad**: matriz creada; endpoints ofertas/demandas siguen p?blicos por contrato/tests actuales ? requiere decisi?n de producto antes de cambio.
- **JWT**: auditor?a documentada; migraci?n cookies HttpOnly+CSRF/BFF pendiente.
- **Matching/jobs**: stale-run handling a?adido (`ENRUTA_MATCH_RUN_STALE_SECONDS`, default 300) + test; falta concurrencia/heartbeat.
- **L1**: contrato `logistics-l1/0.1` activo con tests; doc integraci?n `docs/CONTRATO_INTEGRACION_L1.md`; faltan idempotency/correlation expl?citos y prueba consumidor externo.
- **Procedencia**: dise?o `real_node/calibrated_synthetic` documentado; migraci?n BD/API pendiente.
- **Frontend**: React principal consolidado; faltan E2E autenticado, a11y completa, sync mapa lista?mapa.
- **Go/No-Go**: NO-GO producci?n/piloto real; GO staging/demo controlada. Bloqueos externos: dominio/TLS/secrets/Postgres gestionado/backups/piloto real/gobernanza repo.
