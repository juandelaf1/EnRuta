# ENRUTA — Fase 6: Seguridad, procedencia, fiabilidad y validación funcional

> Fecha: 2026-11-27  
> Estado: avance de auditoría/propuestas/hardening incremental. **Sin commit/push, sin resolución de divergencia git, sin cambios incompatibles de contrato.**

## 1. Protección del repositorio

- Raíz verificada: `C:/Users/JUAN/Desktop/Proyectos/EnRuta`.
- `master @ 8841a10`, divergencia `origin/master [ahead 2, behind 3]` — no resuelta.
- Worktree sucio (modificados + untracked). No se tocaron archivos de CASE.
- Artefactos locales excluidos de entrega: `.dash_pid`, `.preview_pid*`, `_visual_review/`.

## 2. Auditoría de seguridad y matriz de visibilidad

### 2.1 Hallazgo actual (confirmado por código/tests)

| Endpoint | Auth actual | Riesgo |
|---|---|---|
| `GET /ofertas` | Público | Expone `transportista_id`, coords exactas, precio, procedencia |
| `GET /ofertas/{id}` | Público | Idem por recurso |
| `GET /demandas` | Público | Expone `productor_id`, coords exactas, kg, urgente, costes |
| `GET /demandas/{id}` | Público | Idem por recurso |
| `POST /ofertas` | Auth + rol transportista/ambos | OK |
| `POST /demandas` | Auth + rol productor/ambos | OK |
| `GET /matches` | Auth + scoping por pertenencia | OK |
| `POST /matches/{id}/accept` | Auth + pertenencia al match | OK |
| `POST /matches/run` | Auth + admin/config en prod | OK |

Tests que fijan comportamiento público: `tests/test_security_p0.py` (`GET /demandas` sin auth 200, `GET /ofertas/{id}` inexistente 404 sin auth), `tests/test_prod_hardening.py`.

### 2.2 Matriz de visibilidad objetivo

| Campo | Nivel 1 Descubrimiento público | Nivel 2 Usuario autenticado | Nivel 3 Propietario | Nivel 4 Operador/admin |
|---|---:|---:|---:|---:|
| Municipio/localidad origen-destino | Sí | Sí | Sí | Sí |
| Provincia/zona territorial | Sí | Sí | Sí | Sí |
| Tipo carga/producto | Sí | Sí | Sí | Sí |
| Capacidad/kg aproximado o rango | Rango/opcional | Sí | Sí exacto | Sí |
| Disponibilidad/activa | Sí | Sí | Sí | Sí |
| Fecha/ventana | Sí (si aplica) | Sí | Sí | Sí |
| Precio/ingreso estimado | Opcional, marcado estimado | Sí | Sí | Sí |
| Coordenadas exactas | No por defecto | Según necesidad | Sí | Según necesidad |
| `transportista_id`/`productor_id` interno | No | No | Sí (propio) | Según necesidad |
| Datos personales/contacto | No | No | Sí | Según permisos |
| Observaciones privadas | No | No | Sí | Según permisos |
| IDs internos de recurso | Evaluar (público opaco) | Sí | Sí | Sí |

## 3. Propuesta DTO público/privado (compatible, no aplicada)

### 3.1 Estrategia
- **No romper** contratos actuales en esta fase.
- Introducir DTOs nuevos versionados o endpoints explícitos:
  - `GET /public/ofertas` → `OfertaPublicSummary` (sin owner interno, coords aproximadas/redondeadas o zona, sin PII).
  - `GET /public/demandas` → `DemandaPublicSummary`.
  - Mantener endpoints actuales temporalmente con flag de deprecación documentada, o mover detalle completo a autenticado.
- React: marketplace público usa DTO resumen; “Mis operaciones”/detalle usa DTO autenticado.
- Consumidores L1 externos: no afectados por `/ofertas,/demandas` si usan `/matches/evaluate`.

### 3.2 DTO público propuesto (ejemplo)

```json
OfertaPublicSummary {
  id: string|int publico-opaco (evaluar),
  origen_zona: "Sevilla",
  destino_zona: "Madrid",
  capacidad_rango_kg: "500-1000",
  fecha: "2026-12-01",
  activa: true,
  procedencia: "demostracion|estimado|...",
  estimaciones: {"precio":"orientativo"}
}
```

### 3.3 Compatibilidad
- Cambio incompatible si se eliminan campos existentes. Requiere versión de API, periodo de deprecación, actualización OpenAPI/cliente TS/tests.
- **Decisión de producto requerida**: ¿EnRuta es marketplace público abierto o autenticado?

## 4. Estado JWT / propuesta

| Opción | Pros | Contras | Encaje React+Vite+FastAPI |
|---|---|---|---|
| A. Actual Bearer en localStorage | Simple, ya funciona | XSS puede robar token | Funcional, riesgo residual alto |
| B. Cookies HttpOnly+Secure+SameSite+CSRF | Mitiga robo por XSS, estándar web | Requiere CSRF, CORS credentials, cambios backend/frontend, flujo refresh | Buena opción media plazo |
| C. BFF/session server-side | Aísla tokens del browser | Más complejidad/despliegue | Útil si hay múltiples clientes/dominos |

**Recomendación**: A corto plazo con mitigaciones (CSP, no logs, revisión XSS, UX expiración). Plan B como objetivo, con diseño previo y tests. No implementar cookies incompletas.

**Tests actuales**: auth P0 existentes. Pendiente: refresh rotation, revocación efectiva distribuida, logout cross-tab, expiración/401 UX.

## 5. Robustez matching/workers

### Estado actual
- `match_runs`, async 202, idempotencia scope/key, auto-enqueue, worker `python -m src.workers.match_worker`.
- Stale handling añadido: `ENRUTA_MATCH_RUN_STALE_SECONDS` default 300, marca `failed/stale_running`.
- Claim: Postgres `FOR UPDATE SKIP LOCKED` esperado por diseño; SQLite best-effort.

### Riesgos
- Job legítimo > 300s puede marcarse stale (falso positivo).
- No hay heartbeat/lease renovable; stale se basa en `started_at`.
- Concurrencia multi-worker no probada en integración.

### Propuesta incremental
- Añadir `heartbeat_at` o renovar `started_at` durante ejecución larga.
- Claim atómico con lease: `status=running, lease_expires_at=now+N`.
- Reaper solo marca stale si lease expirado y sin heartbeat reciente.
- Tests: dos workers, claim único, crash worker, job largo con heartbeat, reintento idempotente.

### Validación realizada
- `test_stale_running_match_run_is_marked_failed` PASS.
- `test_matches_run_can_be_enabled_explicitly` PASS.
- **Pendiente**: pruebas concurrencia/lease/SQLite-Postgres.

## 6. Procedencia estructurada de datos

### Diseño objetivo (compatible)
- Tablas: `data_sources`, `entity_provenance`.
- Campos opcionales en entidades: `data_origin`, `data_source_id`, `provenance_status`, `is_estimated`, `observed_at`, `updated_source_at` (nombres por confirmar con migración).
- Taxonomía: `REAL`, `DEMOSTRACION`, `SIMULADO`, `ESTIMADO`, `FUENTE_EXTERNA`, `DESCONOCIDO`.

### Estado
- **Diseño documentado** en `docs/DATASET_CALIBRADO.md`.
- **No implementada migración/contrato/UI estructurada** en esta fase para evitar cambio amplio sin validación completa.
- Recomendación: migración Alembic aditiva + campos opcionales en respuestas + etiquetas UI; no asignar `REAL` sin evidencia.

### Reglas
- Base municipal real/curada: procedencia real/curada documentada.
- Seed demo: `DEMOSTRACION`/`SIMULADO` según evidencia.
- Costes/CO₂/desvíos/ahorros: `ESTIMADO`.
- OSRM/Nominatim/SkyCast: `FUENTE_EXTERNA` cuando aplique.

## 7. MapLibre

### Estado actual
- Puntos, líneas, leyenda, popups básicos, ajuste bounds.
- Detalles en páginas dedicadas; mapa no sincronizado bidireccionalmente con listados.

### Pendiente (requerido)
- Selección listado→mapa y mapa→listado.
- Resaltado entidad seleccionada.
- Capas diferenciadas ofertas/demandas/coincidencias.
- Popup con enlace a detalle.
- Clustering.
- Estado sin coordenadas.
- Degradación OSRM/fallback etiquetada.

## 8. Proveedores externos

| Proveedor | Estado | Degradación |
|---|---|---|
| OSRM público | Usado | Sin SLA; fallback Haversine/estimado; etiquetar aproximación |
| Nominatim | Proxy `/geo/geocode` | Caché/rate/respeto política; error manejable en UI |
| SkyCast/WeatherClient | Abstracción provider | Fallo no bloquea matching básico; `weather_procedencia=no_disponible:*` |

## 9. Pruebas E2E y accesibilidad

- **Vitest**: 2 passed.
- **Playwright**: config presente; flujos autenticados pendientes (productor, transportista, matching, seguridad, visibilidad).
- **A11y**: pendiente revisión completa teclado/focus/contraste/ARIA/responsive.

## 10. Contrato L1 POOLAR

- `POST /matches/evaluate` mantiene `contract_version="logistics-l1/0.1"`.
- Auth M2M scope `logistics:evaluate` OK. Degradación weather OK. Procedencia/estimaciones presentes.
- Tests: `test_contract_health.py`, `test_evaluate_contract.py`, `test_m2m.py`.
- Propuesta compatible: añadir `idempotency_key`, `correlation_id` echo/header, catálogo errores/warnings, prueba consumidor externo. **No cambios incompatibles**.

## 11. PostgreSQL y despliegue

- SQLite dev OK. Postgres target CI existe; no ejecutado esta sesión.
- Alembic presente. Falta validar migraciones/backup/restore en entorno real.
- No incorporar K8s/Kafka/Spark/servicios pago.

## 12. Dash

- Legado interno. Sin nuevas features. No retirar hasta paridad validada y autorización.

## 13. Go/No-Go

| Nivel | Estado | Motivo |
|---|---|---|
| Demo | GO | Build/tests OK, etiquetado demo |
| Staging controlado | GO condicionado | Requiere config/env/secretos mínimos |
| Piloto controlado | NO-GO | Falta procedencia estructurada, hardening visibilidad/auth, E2E/a11y, datos/piloto reales, backups |
| Producción comercial | NO-GO | Bloqueos externos + evidencia real + seguridad/operación completas |

## 14. Archivos modificados/creados (Fase 6, no commit)

- Creado: `docs/PHASE6_STATUS_REPORT.md`
- Existentes de fases previas en worktree: ver `docs/PHASE5_PRODUCTION_HARDENING_AUDIT.md` §12.

## 15. Deuda técnica restante

1. Decisión producto: política visibilidad pública/resumen vs autenticado.
2. DTO público/privado + versionado contrato + migración frontend/consumidores.
3. Auth hardening: cookies HttpOnly+CSRF/BFF, revocación refresh distribuida.
4. Worker lease/heartbeat + pruebas concurrencia SQLite/Postgres.
5. Migración procedencia aditiva + API + UI + OpenAPI + tests.
6. MapLibre sync bidireccional/capas/clustering.
7. Playwright E2E + a11y QA.
8. PostgreSQL backup/restore/staging real.
9. Retirada Dash tras paridad validada.
10. Resolución divergencia git (solo tras revisión manual).

## Validación ejecutada

```bash
python -m ruff check src tests         # All checks passed
python -m pytest -q                    # 29 passed
cd frontend && npm run build           # OK
cd frontend && npm run test -- --run   # 2 passed
```