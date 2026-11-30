# EnRuta — Visión y backlog (documento de preservación)

> Propósito: **preservar la perspectiva original** de lo que se quería lograr con EnRuta, junto con el estado verificado y el backlog técnico. Este documento no se sobreescribe con cambios tácticos; se actualiza añadiendo contexto/fechas.

## Visión de producto (núcleo, estable)
**“Uber de pequeños productores rurales”.** Emparejar envíos de pequeños productores con repartidores/transportistas que tengan capacidad y estén cerca (o con desvío aceptable), reduciendo coste, ineficiencia y CO₂, y facilitando la distribución rural.

Formulación histórica (README 866c232/0812e0c, producto auténtico): *“Collaborative Rural Logistics Platform — conectar productores rurales con transportistas que tienen capacidad disponible en sus rutas. Reducir costes, desperdicio alimentario y emisiones de CO₂.”* Matching con scoring geoespacial (OSRM + Haversine), por desvío/capacidad/urgencia.

> Nota histórica: el commit `8abc55a` ("Analytics Engineering experiment / transporte público", DuckDB/GeoPandas/Streamlit) reencuadró mal el *producto*. Decisión UI actual: plataforma principal React+FastAPI; Dash legado/interno; Streamlit no implementado y fuera del plan activo.

## Estado actual verificado (2026-11-08)
- Pipeline: base municipal **real/curada** (446 municipios, coords + población INE 2024, `ingestors/municipios_data.py`); refresco INE best-effort con fallback (`ingestors/ine.py`). **Actores/ofertas/demandas sintéticos (seed 42)** en `pipeline.step3`, etiquetados como simulación — *no* son registros reales MAPA/MITMA.
- Matching: `matching/engine.py` (prefiltro Haversine + OSRM driving) → desvío/score; pricing/CO₂ heurísticos (`pricing.py`).
- Clima (Seam 1, verificado en vivo): `weather/client.py` consume SkyCast `/route-weather` (AEMET en España + fallback Open-Meteo), ajuste por riesgo; `validate-observation` operativo en SkyCast.
- Interfaces: API FastAPI (`src/api`) + dashboard Dash (`src/dashboard.py`), SQLite `data/enruta.db`. OSRM público sin SLA.

## Backlog/objetivo técnico (herramientas deseadas, no implementadas)
Estas herramientas se quieren usar para hacer el producto real/analítico (aplicadas al *producto logístico rural*, no a transporte público):
- **GeoPandas + Shapely (+ PyProj)**: proximidad/cobertura real, buffers, joins espaciales productor↔repartidor; mejorar/sustituir clustering Haversine y preparar H3.
- **DuckDB (+ Parquet)**: capa analítica sobre rutas/matches/CO₂/KPIs (convive con SQLite transaccional).
- **Streamlit**: fuera del plan activo (no implementado). Anal?tica integrada en React; Dash solo interno/legado si se necesita.
- **Datos reales**: evolución desde actores sintéticos a actores/ofertas reales (MAPA/MITMA/partners/carga operativa) — *go/no-go* de producto operativo.
- **H3**: clustering/indexación compatible con ecosistema (SkyCast/GeoRisk/Anexo) donde tenga sentido.

## Relación con Poolar/Trama Abierta (principio de producto, no duplicar)
Poolar/Trama Abierta es “infraestructura abierta de cooperación” (necesidades/capacidades/recursos/matching, decisiones, auditoría). **No construir dos productos iguales.**

**Requisito estratégico:** EnRuta debe funcionar en **doble modo**:
1. **Producto autónomo completo, vendible por separado**: resuelve de punta a punta el matching logístico rural (“Uber de pequeños productores rurales”) con su propia operación/datos/valor.
2. **Módulo acoplable a Poolar**: expone el **dominio logístico rural** (emparejamiento envíos/capacidad, routing/desvío, coste/CO₂, clima) como capacidad consumible por Poolar vía **contratos/API/puertos** (p.ej. dominio `logistics`; delegación tipo `Matching/Geo/Optimization`), sin que Poolar reimplemente la logística ni EnRuta duplique la orquestación genérica de Poolar.

Implicación: mantener límites claros (EnRuta = especialización logística; Poolar = cooperación/orquestación genérica) y un contrato de integración estable, preservando la autonomía comercial/operativa de EnRuta.

## Documentos relacionados
- `docs/SKYCAST_INTEGRATION.md` (seam clima)
- `../../PLAN_IMPLEMENTACION_ENRUTA.md`, `../../PROJECT_RADAR.md` (raíz workspace)
- README histórico: `git show 866c232:README.md` (producto auténtico)
- Commits: `8abc55a` (reencuadre erróneo de producto, tooling deseado)

## Actualización verificada (2026-11-29)

### Avances (este repo)
- **Contrato L1 EnRuta (Track 1):** `/matches/evaluate` stateless enriquecido con coste/ahorro desglosado, clima opcional (`include_weather`) con degradación por match, `procedencia_detalle` por aspecto, validación de límites (lotes/top_k/detour). `/health` expone `contract_version`, `capabilities` y `data_provenance`. M2M D5 (`logistics:evaluate`) operativo. OpenAPI y contrato actualizados.
- **Hardening autónomo (Track 2, parcial):** paginación `limit/offset` en listados de ofertas/demandas; migración FastAPI lifespan; limpieza ruff/imports.
- **Backlog técnico iniciado (Track 3, parcial):** `src/geo/proximity.py` (buffers/joins espaciales "quién está cerca" con GeoPandas+Shapely y fallback Haversine); `src/analytics/export.py` (export SQLite→Parquet y consultas DuckDB) + deps `duckdb/pyarrow`.
- **Scaffold datos reales (Track 4, sin recortar alcance):** `src/ingestors/real_sources.py` define contratos de ingesta real y procedencia P1 (`observado/estimado/sintetico/simulado`) sin inventar datos.
- **GPS traces + H3 (2026-11-30):** `src/ingestors/gps_traces.py` ingesta GPX/GeoJSON con procedencia `observado:gps_trace`; `src/geo/h3_index.py` indexación H3 opcional (fallback explícito si falta `h3`). Sin integración Strava directa; se adopta patrón de trazas estándar.
- **Conectividad rural / offline-first (2026-11-30, decisión registrada):** sin Wi‑Fi/cobertura, la estrategia es **offline-first** (cola local, idempotencia, sync diferido, timestamp captura vs sincronización, procedencia `observado`). **BLE** solo para periféricos cercanos (tracker/sensor móvil↔dispositivo), no como canal principal. Wi‑Fi Direct/P2P solo casos puntuales; SMS/LoRa/satélite solo para mensajes críticos según coste/cobertura. Tiempo real opt-in con consentimiento, minimización y retención limitada.
- **CO2 calculator profesionalizado (2026-11-30):** `src/emissions.py` centraliza cálculo con factor explícito versionado (`ENRUTA_CO2_KG_PER_KM`, default heurístico legacy), procedencia `estimado:heuristica_factor_emision`, `calibrado=false`. Pendiente calibración con fuentes MITECO/MITMA/operador antes de KPI operativo.
- **Cierre técnico A (2026-11-30, continuación):** authZ match_runs scoped por owner/admin + cleanup stale seguro; validación `OfertaEval/DemandaEval` con `Field`; E2E smoke/flow/accept+correlation+resilience (degradación weather, idempotencia, 403 con correlation); `ProvinciaResponse.procedencia`; warning prod si `DATABASE_URL` sqlite; docs `INTEGRACION_POOLAR_L1.md` y `RUNBOOK_OPERACIONES.md`; OpenAPI regenerada.
- **Hardening adicional (2026-11-30):** error shape global backward-compatible (`detail` + `error.code/message/correlation_id`), migración aditiva procedencia estructurada (`procedencia_tipo/source_id/observed_at/model_version` en ofertas/demandas/matches) + campos en modelos API/create, guard procedencia observada/admin, endpoint `POST /matches/{id}/status` con máquina de transiciones y timestamps (`status_updated_at/accepted_at/delivered_at/cancelled_at`), test consumidor mock Poolar, snapshot OpenAPI, catálogo errores, scripts backup/restore/check-config/retention, alertas Prometheus baseline, doc privacidad/retención, guard opcional `ENRUTA_METRICS_TOKEN`, filtros `procedencia_tipo`, audit persistido en status/accept; tablas `data_sources/entity_provenance/audit_log/match_status_history` + migraciones + rutas admin `/provenance/*` + auto `entity_provenance` en create; CSP/Permissions-Policy; tests negativos contrato; endpoints admin (users/audit-log/match-history) y `POST /auth/change-password`; suite **59 passed, 1 skipped**.

### Pendiente para cierre de alcance planeado
- **Track 1:** catálogo formal errores/warnings + snapshot OpenAPI en CI; completar procedencia estructurada end-to-end (persistir/enlazar source, UI, filtros); adaptador Poolar en repo Poolar (fuera); espejo health/capabilities SkyCast (fuera).
- **Track 2:** flujo autónomo vendible completo (seguimiento completo con auditoría persistida, roles/permisos finos, visibilidad/PII/retención, UX operativa, observabilidad/SLOs operativos, Postgres gestionado+migraciones+backup/restore validados, hardening deploy).
- **Track 3:** cobertura/proximidad integrada en matching/producto, marts/KPIs DuckDB, decisión/implementación UI (Dash/Streamlit/convivencia), H3 donde aporte.
- **Track 4 (go/no-go):** ingestas reales MAPA/MITMA/partners/carga operativa, piloto con fuente real, separación estricta observado vs simulado end-to-end. Depende de fuentes/partners externos.

## Decisión estratégica (2026-11-30): dos escenarios, sin desviar

### Escenario A — Más viable ahora (cerrar primero)
**Producto autónomo logístico rural (España) + integrable en Poolar L1.**
- Cerrar L1: contrato, procedencia, auth m2m, E2E, observabilidad.
- Cerrar flujo autónomo vendible MVP: oferta/demanda/match/aceptación/seguimiento, roles, datos operativos, despliegue prod.
- Datos reales acotados (piloto go/no-go), sin simular como observado.
- Sin ampliar modos/países antes de validar unidad económica y operación.

### Escenario B — Escalabilidad posterior (registrado, no ejecutar ahora)
**Motor logístico embebible multi-plataforma/multi-país/multi-modo** (tipo “BlaBlaCar de paquetes”, integrable en Wallapop/MercadoLibre/etc.).
- Abstraer `TransportMode` y `MarketConfig` por país/región (moto/coche/furgoneta/bici/lancha...).
- Parametrizar coste/CO2/SLA/restricciones/verificación por modo y mercado.
- Integración B2B/API: quote, booking, tracking opt-in, webhooks; plataforma mantiene pago/UX/disputa.
- Prerrequisitos: Escenario A cerrado, datos reales, hardening prod, modelo legal/seguro por mercado.
