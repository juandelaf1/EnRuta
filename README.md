# EnRuta

**“Uber de pequeños productores rurales”**: empareja envíos de pequeños productores con repartidores/transportistas que tienen capacidad y están cerca (desvío aceptable), optimizando ruta, coste y CO₂, con ajuste por riesgo climático.

> **Producto en doble modo:** (1) **autónomo, completo y vendible por separado**; (2) **módulo logístico acoplable a [Poolar](../../Trama_Abierta/poolar/README.md)** vía contrato/API, sin duplicar la orquestación genérica de Poolar. Detalle preservado en [`docs/VISION_Y_BACKLOG.md`](docs/VISION_Y_BACKLOG.md).

## Estado actual (actualizado 2026-11-30)

*MVP de simulaci?n/decisi?n ? honesto, sin m?tricas falsas.*

- **Base geogr?fica real/curada:** 446 municipios con coords + poblaci?n INE 2024 (`src/ingestors/municipios_data.py`), cobertura provincial. Refresco INE Tempus3 best-effort con fallback (`src/ingestors/ine.py`).
- **Actores sint?ticos (simulaci?n reproducible, seed 42):** productores, transportistas, ofertas y demandas generados en `pipeline.step3`. **No son registros reales** de MAPA/MITMA/empresas.
- **Matching:** `src/matching/engine.py` ? prefiltrado Haversine + refinamiento OSRM (driving) ? desv?o extra/km/% y score (urgencia + aprovechamiento). Estimaciones de coste/CO? heur?sticas (`src/pricing.py`).
- **Clima (Seam 1):** `src/weather/client.py` consume SkyCast `POST /api/v1/route-weather` (AEMET en Espa?a + fallback Open-Meteo) y aplica `adjust_route_by_weather`. Ver `docs/SKYCAST_INTEGRATION.md`.
- **Interfaces/ops:** Plataforma web **React+Vite** (`frontend/`, auth/roles, ofertas/demandas/matches/mapa/anal?tica, detalle oferta/demanda, operaciones) + API **FastAPI** (`src/api`, JWT/bcrypt; contratos M2M opcionales con API key+scopes, rate limit in-memory u opcional Redis `REDIS_URL`, auditor?a JSONL opcional `ENRUTA_AUDIT_FILE`, `/health`+`/ready`). Dashboard **Dash** (`src/dashboard.py`) queda como **legado/interno**; la anal?tica de producto vive en React (`/analitica`).
- **Visibilidad/privacidad (7.1):** nuevos endpoints p?blicos de descubrimiento `GET /ofertas/public` y `GET /demandas/public` con DTOs resumen (sin IDs internos de propietario ni coordenadas exactas; coords redondeadas). Los endpoints legacy `GET /ofertas`, `/ofertas/{id}`, `/demandas`, `/demandas/{id}` se mantienen por compatibilidad pero est?n marcados **deprecated** en OpenAPI.
- **Procedencia (7.4 parcial):** groundwork aditivo en BD/modelos/API (`procedencia_tipo/source_id/observed_at/model_version`, tablas `data_sources`/`entity_provenance`/`audit_log`); migraci?n Alembic `d4e5f6a7b8c9`. Falta normalizar taxonom?a can?nica y completar UI/contratos.
- **Persistencia:** **SQLite** dev (`data/enruta.db`); objetivo prod Postgres+Alembic. Plantilla: `docker-compose.prod.yml`.
- **Limitaciones:** actores/ofertas simulados (no operativo sin datos reales/partners); OSRM p?blico sin SLA (fallback Haversine); coste/CO? = estimaciones. M?tricas de negocio solo con datos observados.

## Visión / backlog (objetivo, no implementado)
Backlog técnico (aplicado al producto logístico rural) — ver [`docs/VISION_Y_BACKLOG.md`](docs/VISION_Y_BACKLOG.md):
- **GeoPandas + Shapely (+ PyProj):** proximidad/cobertura real, buffers/joins espaciales (“quién está cerca”), evolución de `geo/engine.py`/H3.
- **DuckDB (+ Parquet):** capa analítica sobre rutas/matches/CO₂/KPIs (convive con SQLite).
- **UI (decisión tomada):** plataforma principal **React+FastAPI**. Dash queda como herramienta interna/legada; **Streamlit no está implementado** y se retira del plan activo salvo necesidad concreta. Analítica operativa integrada en React (`/analitica`, role-aware).
- **Datos/actores reales:** ingesta MAPA/MITMA/partners o carga operativa (**go/no-go** de producto operativo/vendible en modo real).
- **Contrato logístico estable y acoplamiento Poolar (L1):** ver [`docs/CONTRATO_LOGISTICO_POOLAR.md`](docs/CONTRATO_LOGISTICO_POOLAR.md).

## Relación con Poolar (sin duplicar)
- **EnRuta** = especialización logística (cercanía, ruta/desvío, capacidad, coste/CO₂, clima). **Poolar** = cooperación/orquestación genérica (personas/orgs, necesidades/capacidades, iniciativas, decisiones, auditoría).
- Poolar **delega** el cálculo logístico a EnRuta (contrato/API); EnRuta **no** reimplementa la orquestación genérica. Mismo motor, dos empaquetados: autónomo vendible + módulo acoplable.

## Stack (actual)
| Capa | Tecnología |
|---|---|
| Lenguaje | Python 3.11+ |
| Datos/matching | pandas, SQLite (`data/enruta.db`) |
| Georrouting | Haversine + OSRM (HTTP) |
| API | FastAPI, Uvicorn, Pydantic, python-jose, bcrypt |
| Frontend | React, Vite, Tailwind, Recharts, MapLibre |
| Dashboard legado | Dash, Plotly (interno/legado) |
| Clima (seam) | SkyCast `/route-weather` (AEMET/Open-Meteo) vía `WeatherClient` |

## Uso rápido
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -r requirements.txt

python run.py pipeline   # base real + simulación (seed 42)
python run.py match      # calcular matches
python run.py api        # http://127.0.0.1:8000/docs
python run.py dashboard  # http://127.0.0.1:8050
```
> Clima vía SkyCast: `WeatherClient("skycast", base_url="http://127.0.0.1:8000/api/v1")`. Ver `docs/SKYCAST_INTEGRATION.md`.

## Frontend (MVP profesional)

```bash
cd frontend
npm install
npm run dev
```

- UI: `http://127.0.0.1:5173`
- Proxy dev: `/api` -> `http://127.0.0.1:8000` (configurado en `frontend/vite.config.ts`)
- Requiere API arrancada (`python run.py api`).

## Estructura
```text
EnRuta/
├── run.py, requirements.txt, data/, tests/
├── docs/
│   ├── VISION_Y_BACKLOG.md          # visión preservada (fuente de verdad de intención)
│   ├── CONTRATO_LOGISTICO_POOLAR.md # acoplamiento L1 con Poolar (sin duplicar)
│   └── SKYCAST_INTEGRATION.md
└── src/
    ├── pipeline.py, database.py, pricing.py, dashboard.py
    ├── matching/engine.py
    ├── geo/engine.py
    ├── weather/client.py
    ├── api/ (main, routes: auth/ofertas/demandas/matches/weather)
    └── ingestors/ (municipios_data real curada, ine best-effort, provincias/coords)
```

## Testing

```bash
# Backend
python -m ruff check src tests
python -m pytest -q

# Frontend
cd frontend
npm run build
npm run test -- --run
```

> Nota: en entornos con worktree sucio/hist?rico, si `pytest -q` en un solo proceso se cuelga, ejecutar por ficheros o en CI/entorno limpio. Ver `docs/NEXT_STEPS.md`.

## Documentaci?n clave

- `docs/NEXT_STEPS.md` ? prioridades y estado de cierre.
- `docs/PHASE5_PRODUCTION_HARDENING_AUDIT.md` ? auditor?a t?cnica/Go-NoGo.
- `docs/PHASE6_STATUS_REPORT.md` ? seguridad, procedencia, jobs, paridad.
- `docs/CONTRATO_INTEGRACION_L1.md` ? integraci?n L1 con POOLAR.
- `docs/JWT_SECURITY_AUDIT.md` ? auditor?a de sesi?n/JWT.
- `docs/DATASET_CALIBRADO.md` ? plan de procedencia/datos calibrados.
- `docs/PRODUCTION_ROADMAP.md` / `docs/PILOT_GO_NO_GO.md` ? roadmap y criterios piloto.

## Licencia

MIT (ver `LICENSE` si aplica en el repositorio).
