# Deploy Staging (VM + Postgres + Worker)

## 1. Prerrequisitos
- VM Linux con Docker + Docker Compose v2.
- DNS del dominio apuntando a la VM (para TLS Caddy).
- Secretos generados: `ENRUTA_SECRET_KEY`, `POSTGRES_PASSWORD`.

## 2. Preparar entorno
```bash
cp .env.staging.example .env.staging
# Editar .env.staging con valores reales (NO commitear)
```

Revisar mínimo:
- `ENRUTA_ENV=staging` o `production`
- `ENRUTA_SECRET_KEY` fuerte
- `ENRUTA_CORS_ORIGINS=https://tu-dominio`
- `POSTGRES_PASSWORD` fuerte
- `ENRUTA_ENABLE_DOCS=false`
- `ENRUTA_MATCH_RUN_MODE=worker`

## 3. Levantar stack
```bash
docker compose --env-file .env.staging -f docker-compose.staging.yml pull
docker compose --env-file .env.staging -f docker-compose.staging.yml up -d
```

> Por defecto usa `ENRUTA_IMAGE=juandelaf/case:enruta-latest`. Para build local, reemplaza `image:` por `build:` en `api/worker` o usa una imagen propia.

## 4. Migraciones
```bash
docker compose --env-file .env.staging -f docker-compose.staging.yml exec api alembic upgrade head
```

Si la DB ya tenía tablas creadas antes de Alembic:
```bash
docker compose --env-file .env.staging -f docker-compose.staging.yml exec api alembic stamp head
```

## 5. Smoke test
```bash
bash scripts/smoke_staging.sh https://tu-dominio
# o local en VM:
bash scripts/smoke_staging.sh http://localhost:8000
```

PowerShell:
```powershell
./scripts/smoke_staging.ps1 -BaseUrl https://tu-dominio
```

## 6. Checks operativos
- `/health` 200, `/ready` 200 con DB connected.
- `POST /matches/run` devuelve 202; worker procesa y `GET /matches/runs/{id}` pasa a `done/failed`.
- Logs JSON (`LOG_FORMAT=json`) y `X-Correlation-Id` presente.
- Si `ENRUTA_METRICS_ENABLED=true`, proteger `/metrics` en edge (no exponer público).
- Backups Postgres + prueba de restore.

## 7. Rollback básico
- Mantener imagen anterior (`ENRUTA_IMAGE_TAG`).
- Rollback app: redeploy tag anterior.
- Migraciones: forward-only por defecto; restaurar backup DB si una migración rompe compatibilidad.