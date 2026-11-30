# Runbook de Operaciones — EnRuta (Escenario A)

> Objetivo: operación mínima production-grade para el MVP EnRuta. Este runbook cubre lo controlable en repo; la provisión de infraestructura gestionada (Postgres, secretos, monitoring, edge TLS) se hace en el entorno de despliegue.

## 1. Configuración por entorno

| Variable | Dev/Test | Producción |
|---|---|---|
| `ENRUTA_ENV` | `development`/`test` | `production` |
| `ENRUTA_SECRET_KEY` | dev | **obligatorio**, secreto fuerte desde secret manager |
| `ENRUTA_CORS_ORIGINS` | localhost | **explícito**, sin `*` |
| `ENRUTA_ENABLE_DOCS` | `true` | `false` por defecto (habilitar solo bajo control) |
| `DATABASE_URL` | sqlite | **PostgreSQL gestionado** recomendado |
| `ENRUTA_M2M_KEYS` | opcional | secret manager; formato `id:secret:scope` |
| `SENTRY_DSN` | opcional | recomendado |
| `ENRUTA_METRICS_ENABLED` | opcional | `true` si hay scraping interno; proteger `/metrics` en edge |
| `LOG_FORMAT` | `text` | `json` recomendado |

Arranque falla en prod si: `ENRUTA_SECRET_KEY` es default/vacío, o `ENRUTA_CORS_ORIGINS` contiene `*`.

## 2. Base de datos y migraciones

### SQLite (dev/local)
- Por defecto: `data/enruta.db`.
- Backup simple (en frío o con snapshot consistente):
  ```bash
  sqlite3 data/enruta.db ".backup 'data/enruta-backup.db'"
  ```
- Restore: reemplazar archivo con servicio detenido.

### PostgreSQL (recomendado prod)
- Configurar `DATABASE_URL=postgresql+psycopg://...`
- Migraciones:
  ```bash
  alembic upgrade head
  ```
- Verificar:
  ```bash
  alembic current
  ```
- Backup (ejemplo pg_dump):
  ```bash
  pg_dump --format=custom --file=enruta.dump "$DATABASE_URL"
  ```
- Restore:
  ```bash
  pg_restore --clean --if-exists --dbname="$DATABASE_URL" enruta.dump
  ```
- **Validar restore** periódicamente en entorno staging (no solo crear backup).

## 3. Observabilidad

- **Logs**: `LOG_FORMAT=json`, incluir `correlation_id` (ya soportado por `src/config.py`).
- **Correlation**: enviar/propagar `X-Correlation-Id`; EnRuta lo ecoa y lo añade a logs.
- **Sentry**: configurar `SENTRY_DSN` y `SENTRY_TRACES_SAMPLE_RATE`.
- **Métricas**: `ENRUTA_METRICS_ENABLED=true` expone `/metrics` (Prometheus). Proteger en edge; no exponer público.
- **Health/Ready**: `/health` (capabilities/contract/provenance), `/ready` (DB).

### SLO mínimos sugeridos (MVP)
- `/health` y `/ready`: disponibilidad alta, alerta si 5xx sostenido.
- `/matches/evaluate` p95: definir umbral tras baseline; alertar por degradación.
- Error rate 5xx: alerta si supera umbral acordado.
- Dependencias opcionales (weather): medir degradaciones `no_disponible:*`, no como 5xx.

## 4. Seguridad operativa

- Secretos solo en secret manager/variables de entorno inyectadas; nunca en repo/frontend.
- Rotación: `ENRUTA_SECRET_KEY` invalida JWT previos; planificar ventana. M2M keys rotables por configuración.
- TLS en edge/proxy; HSTS solo con TLS confirmado (`ENRUTA_HSTS=true`).
- `/docs`, `/redoc`, `/openapi.json` deshabilitados por defecto en prod.
- Rate limits: auth/write/m2m configurables por env.

## 5. Backups y recuperación

- Definir RPO/RTO con negocio antes de piloto/producción.
- Postgres gestionado: backups automáticos + PITR si disponible.
- Validar restore en staging al menos antes de go-live y tras cambios de esquema.
- SQLite: solo dev/demo; no objetivo de HA.

## 6. Despliegue

- Ver `docs/DEPLOY_STAGING.md`, `docs/DEPLOY_FREE_TIER.md`, docker-compose correspondientes.
- Checklist pre-deploy: secrets, CORS, docs off, DB migrada, `/health` ok, `/ready` ok, métricas/logs visibles.
- Rollback: despliegue anterior + migración compatible; evitar migraciones destructivas sin plan.