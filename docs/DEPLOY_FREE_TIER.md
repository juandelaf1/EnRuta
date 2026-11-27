# Despliegue gratis / bajo coste (MVP)

> Objetivo: sacar EnRuta a un entorno público para validación con coste $0 o muy bajo. **No equivale a producción comercial robusta**; es un paso intermedio controlado.

## Limitaciones actuales (leer antes)

- La app usa **SQLite** hoy (`src/database.py`). Sirve para MVP single-node; **no** para multi-instancia, alta concurrencia o producción seria.
- `POST /matches/run` es operación sensible; en prod está deshabilitada por defecto (`ENRUTA_ENABLE_MATCH_RUN=false`).
- OSRM público tiene límites/SLA no garantizado; para producción usar OSRM propio o proveedor gestionado.
- Antes de datos reales/usuarios reales: backups probados, monitoreo, secret manager, Postgres gestionado.

## Stack recomendado ($0 orientativo)

| Componente | Opción free | Notas |
|---|---|---|
| Compute | Oracle Cloud Always Free VM | Docker Compose; tú mantienes OS/parches |
| DB | Neon / Supabase Postgres free tier | **Pendiente migración en app**; hoy SQLite |
| Redis | Upstash Redis free | Para rate limit distribuido; opcional si 1 instancia |
| CI | GitHub Actions | Ya existe `.github/workflows/ci.yml` |
| TLS/DNS | Cloudflare | DNS gratis; Tunnel recomendado |
| Errores | Sentry free tier | Pendiente integrar SDK |
| Uptime | UptimeRobot / Better Stack free | Monitorizar `/health` y `/ready` |

## Opción A — VM única + Docker Compose (recomendada para MVP)

### 1. Preparar VM
- Ubuntu LTS en Oracle Always Free (o cualquier VM).
- Instalar Docker + Compose plugin.
- Crear usuario no-root para deploy; habilitar firewall (80/443/22 solo necesario).

### 2. Configurar secretos
Crear `.env.production` **fuera de git**:

```env
ENRUTA_DOMAIN=api.tu-dominio.com
ENRUTA_ENV=production
ENRUTA_SECRET_KEY=<secreto-largo-aleatorio>
ENRUTA_CORS_ORIGINS=https://tu-frontend.com
ENRUTA_ENABLE_DOCS=false
FORWARDED_ALLOW_IPS=*
ENRUTA_ENABLE_MATCH_RUN=false
ENRUTA_AUTH_RATE_LIMIT=10/minute
ENRUTA_WRITE_RATE_LIMIT=30/minute
ENRUTA_M2M_RATE_LIMIT=120/minute
LOG_LEVEL=INFO
```

Generar secreto:

```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

### 3. Desplegar

```bash
git clone <repo> enruta
cd enruta
cp .env.production .env.production.local # opcional
docker compose --env-file .env.production -f docker-compose.vm.yml up -d --build
docker compose -f docker-compose.vm.yml ps
curl -fsS https://api.tu-dominio.com/ready
```

### 4. Cloudflare Tunnel (recomendado)
- Evita exponer puertos directamente si no quieres gestionar firewall público.
- Crea tunnel, apunta a `http://caddy:80` o al puerto local según topología.
- En VM simple, también vale Caddy con 80/443 abiertos y DNS en Cloudflare.

### 5. Backups (mínimo)
SQLite en volumen Docker:

```bash
docker compose -f docker-compose.vm.yml exec api python -c "import shutil; shutil.copy('/app/data/enruta.db','/app/data/backup-enruta.db')"
docker cp $(docker compose -f docker-compose.vm.yml ps -q api):/app/data/backup-enruta.db ./backup-enruta.db
```

Programar backup diario y probar restore. **Sin restore probado no hay backup**.

## Opción B — PaaS container (más simple, menos control)

- Render/Fly/Railway/Koyeb: desplegar desde Dockerfile.
- Revisar límites free actuales (sleep, CPU, RAM, disco efímero).
- **Cuidado con SQLite en disco efímero**: se pierde al redeploy. En PaaS free, usar Postgres gestionado es casi obligatorio.

## Checklist antes de exponer públicamente

- [ ] `ENRUTA_SECRET_KEY` fuerte en secret manager/env seguro.
- [ ] `ENRUTA_CORS_ORIGINS` explícito (no `*`).
- [ ] `ENRUTA_ENABLE_DOCS=false`.
- [ ] `ENRUTA_ENABLE_MATCH_RUN=false` salvo necesidad controlada.
- [ ] HTTPS activo.
- [ ] `/ready` monitorizado.
- [ ] Backups + restore probado.
- [ ] Rate limits activos y revisados.
- [ ] Logs accesibles; plan para errores (Sentry).
- [ ] Dominio y política de privacidad/terminos si hay usuarios reales.

## Siguiente paso técnico recomendado

Migrar persistencia a **Postgres + Alembic** manteniendo SQLite para dev/tests. Esto desbloquea despliegue PaaS/gestionado y elimina el principal bloqueo de producción.