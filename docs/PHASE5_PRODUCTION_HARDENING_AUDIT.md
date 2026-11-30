# ENRUTA — Fase 5: Auditoría de hardening, autonomía de producto e integración POOLAR L1

> Fecha: 2026-11-27  
> Alcance: auditoría técnica/documental en workspace local EnRuta.  
> Restricciones respetadas: sin commit/push, sin git destructivo, sin resolver divergencia origin/master, sin tocar CASE, sin crear frontend nuevo, sin cambios incompatibles de contrato.

## 1. Auditoría inicial / estado del repositorio

| Item | Estado |
|---|---|
| Raíz repo | `C:/Users/JUAN/Desktop/Proyectos/EnRuta` |
| Branch/HEAD | `master @ 8841a10` (chore: default staging compose to Docker Hub image) |
| Remoto | `origin https://github.com/juandelaf1/EnRuta.git` |
| Divergencia | `master...origin/master [ahead 2, behind 3]` — **NO RESUELTA** |
| Worktree | Sucio: 28 modificados + múltiples untracked (docs, frontend detail/ops, analytics/geo routes, scripts, assets, review artifacts) |
| Riesgo | Rebase previo abortado por conflicto en `src/api/routes/matches.py`; no hacer pull/rebase/merge/reset/clean |

## 2. Auditoría de producción (estado real)

| Componente | Clasificación | Evidencia / notas |
|---|---|---|
| FastAPI + Pydantic v2 | Implementado/parcial | `src/api/*`, validaciones en modelos; falta esquema config centralizado completo |
| React + Vite + TS | Implementado/parcial | Frontend principal; build/test OK; E2E/a11y/map sync pendientes |
| SQLite dev | Implementado | `data/enruta.db`, tests pasan |
| PostgreSQL prod target | Parcial/bloqueado externo | CI `test-postgres` existe; falta entorno gestionado/backups/restore validados |
| Alembic | Parcial | Baseline + migraciones presentes; falta estrategia completa prod/rollback validado |
| Redis | Pendiente/justificar | Rate limit tiene soporte potencial; no dependencia operativa obligatoria aún |
| Matching + workers | Implementado/parcial | `match_runs` async 202, idempotencia scope/key, worker, auto-enqueue; stale handling añadido (300s default). Falta prueba concurrencia/lease/heartbeat |
| JWT/auth | Parcial | access/refresh/logout/token_version/guards/401 interceptor; almacenamiento frontend en localStorage (riesgo XSS). Revocación distribuida refresh blacklist pendiente |
| Rate limits | Parcial | Auth/escrituras/evaluate cubiertos; keying proxy/IP real y Redis multi-instancia por validar |
| Auditoría | Parcial | `audit_integration`, eventos parciales; falta política append-only/retención completa |
| OSRM | Parcial con degradación | Uso externo; público sin SLA; self-host objetivo futuro |
| Nominatim | Parcial | Proxy `/geo/geocode`; requiere caché/rate/fuente/respeto política |
| SkyCast/WeatherClient | Parcial | Provider abstraído, degradación; no duplicar lógica SkyCast |
| Docker/CI | Parcial | Dockerfile non-root, compose staging, CI ruff/pytest-cov/pip-audit/docker; falta scan imagen/digest/push CD completo |
| Despliegue prod | Bloqueado externo | Dominio/TLS/secret manager/Postgres gestionado/backups/Sentry/Grafana |
| Dash | Legado interno | `src/dashboard.py`; sin nuevas features; retirar tras paridad validada |

## 3. Matriz de seguridad y visibilidad de datos

### 3.1 Clasificación (recomendada; no aplicada por contrato/tests actuales)

| Información | Público marketplace | Usuario propietario | Operador/admin autorizado | Estado actual |
|---|---:|---:|---:|---|
| Municipio origen/destino | Sí (resumen) | Sí | Sí | Expuesto en GET públicos |
| Tipo carga/producto | Sí (resumen) | Sí | Sí | Expuesto |
| Capacidad/kg aproximada | Sí (rango/resumen) | Sí exacto | Sí | Expuesto exacto |
| Precio/ingreso estimado | Evaluar (orientativo) | Sí | Sí | Expuesto |
| Coordenadas exactas | **Riesgo** (sensibilidad operativa) | Sí | Según necesidad | Expuesto en GET públicos |
| `transportista_id`/`productor_id` | **No por defecto** | Sí | Según necesidad | Expuesto en respuesta actual |
| Datos personales (email/teléfono) | No | Sí | Según permisos | No en modelos oferta/demanda, pero revisar joins futuros |
| Observaciones privadas | No | Sí | Según permisos | N/A actual |
| Estado activo | Sí | Sí | Sí | Expuesto |

### 3.2 Hallazgo principal
- `GET /ofertas`, `GET /ofertas/{id}`, `GET /demandas`, `GET /demandas/{id}` son públicos y cubiertos por tests (`tests/test_security_p0.py`, `test_prod_hardening.py`). 
- **No cambiar automáticamente**: rompería contrato/tests y puede afectar descubrimiento marketplace. 
- **Riesgo**: exposición de IDs internos y coordenadas exactas; `OperacionesPage` filtra en cliente, lo cual no es autorización.

### 3.3 Propuesta compatible (no implementada)
1. Mantener endpoints públicos para **descubrimiento resumido** con esquema `PublicOfertaSummary/PublicDemandaSummary` (sin IDs internos sensibles, coords redondeadas/opcionales).
2. Añadir endpoints autenticados/propietario para detalle completo (`/me/ofertas`, `/ofertas/{id}` autenticado o `?detail=full` con auth).
3. Versionar contrato OpenAPI, actualizar frontend, añadir tests IDOR/autorización.
4. No ocultar problema con filtrado frontend.

## 4. Estado JWT / sesión

| Control | Estado | Evidencia | Riesgo/acción |
|---|---|---|---|
| Access/refresh/logout | Implementado | rutas auth, tests P0 | OK funcional |
| `token_version` revocación | Implementado parcial | invalidación por versión | No equivale a blacklist distribuida de refresh tokens robados |
| Guards rol backend | Implementado | deps/routes | Mantener; no confiar en UI |
| Interceptor 401 frontend | Implementado | `frontend/src/lib/api.ts` | OK |
| Almacenamiento token | localStorage | `AuthContext.tsx` | **Riesgo XSS** |
| Cookies HttpOnly+CSRF | No implementado | — | Recomendado medio plazo; requiere cambio backend/CORS/CSRF |
| BFF | No implementado | — | Alternativa si despliegue lo requiere |

**Recomendación**: corto plazo CSP/XSS hardening + no-log secrets + UX sesión expirada; medio plazo migración cookies HttpOnly+Secure+SameSite con CSRF o BFF. Ver `docs/JWT_SECURITY_AUDIT.md`.

## 5. Matching y jobs asíncronos

| Área | Estado | Evidencia |
|---|---|---|
| `POST /matches/run` sensible | OK | 202 async, deshabilitado por defecto en prod, admin override, rate limit |
| Idempotencia scope/key | OK | `enqueue_match_run` |
| Auto-enqueue ofertas/demandas | Implementado | rutas create/activate |
| Worker durable | Parcial | `python -m src.workers.match_worker`, claim; falta lease/heartbeat robusto |
| Stale running | Mejorado | `ENRUTA_MATCH_RUN_STALE_SECONDS` default 300, marca `failed/stale_running`; test añadido |
| Concurrencia 2 workers | Pendiente prueba | Requiere test integración/Postgres |
| Ejecución larga legítima | Riesgo | stale timeout puede marcar fallida si >300s; ajustar por entorno o heartbeat |
| Atomicidad claim | Parcial | Postgres SKIP LOCKED mencionado; SQLite best-effort |

**Pruebas ejecutadas**: `test_matches_run_can_be_enabled_explicitly` PASS, `test_stale_running_match_run_is_marked_failed` PASS.

## 6. Procedencia e integridad de datos

| Área | Estado |
|---|---|
| Datos actuales | Demo/sintéticos mayoritariamente; base municipal real/curada; seed 42 |
| `procedencia` en respuestas | Parcial (string en ofertas/demandas/matches/evaluate) |
| `real_node`/`calibrated_synthetic` | Diseñado en `docs/DATASET_CALIBRADO.md`; **no en BD/contrato estructurado** |
| `data_sources`/`entity_provenance` | Propuesta documentada, no migrada |
| Fuentes abiertas ES | Identificadas (MITMA/OTLE/MAPA/datos.gob.es/INE); descargas manuales MAPA/BDOTLE pendientes |
| Scripts calibración | `scripts/generate_calibrated_dataset.py` dry-run por defecto |
| UI transparencia | Banner demo, etiquetas estimado/procedencia cuando existe; falta campo estructurado |

**No afirmar datos reales operativos.** Costes/CO₂/desvíos/ahorros son estimaciones orientativas.

## 7. Contratos y tests L1 / integración POOLAR

| Área | Estado | Evidencia |
|---|---|---|
| `/matches/evaluate` stateless | Implementado | `src/api/routes/matches.py` |
| `contract_version` | `logistics-l1/0.1` | response/model/tests |
| Auth M2M | Implementado | `get_logistics_evaluate_principal`, `ENRUTA_M2M_KEYS`, scope `logistics:evaluate` |
| Idempotencia/correlation | Parcial | correlation/request IDs en observabilidad; idempotency key no explícita en evaluate |
| Procedencia | Parcial | `procedencia`, `procedencia_detalle`, weather procedencia |
| Errores/warnings | Parcial | HTTP errors; warnings no estructurados en schema |
| Tests contrato | Implementados | `test_contract_health.py`, `test_evaluate_contract.py`, `test_m2m.py` |
| Independencia POOLAR | OK por diseño | No imports/modelos Poolar; contrato L1 consumible externamente |
| Documentación integración | Parcial | `docs/CONTRATO_LOGISTICO_POOLAR.md` existente; actualizar con matriz auth/errores/versionado |

**Conclusión L1**: EnRuta puede exponerse como capacidad L1 autónoma; falta formalizar versionado semántico, catálogo de errores, idempotency/correlation explícitos en contrato y pruebas consumidor externo.

## 8. Frontend React / MapLibre / proveedores externos

| Área | Estado |
|---|---|
| React+Vite interfaz principal | Sí |
| RHF+Zod | Parcial (presente en stack; revisar cobertura formularios) |
| OpenAPI TS client | `npm run gen:api` existe; mantener sincronía |
| TanStack Query | Sí |
| MapLibre | Parcial: puntos/líneas/leyenda/popups; falta sync lista↔mapa, resaltado, capas por tipo/coincidencia, clustering, acceso detalle desde mapa |
| OSRM/Nominatim/SkyCast degradación UI | Parcial; mensajes claros pendientes |
| E2E Playwright | Config existe; flujos autenticados pendientes |
| A11y/responsive | Parcial; QA completa pendiente |

## 9. Paridad React/Dash y plan de retirada

| Función | React | Dash | Clasificación |
|---|---|---|---|
| KPIs/analytics | Sí | Sí | Cubierta |
| Gráficas | Sí | Sí | Cubierta |
| Mapa operativo | Sí | Sí | Parcial (React mejor producto) |
| Tabla/coincidencias | Sí | Sí | Cubierta |
| Auth/RBAC/CRUD/matching ops | Sí | No | Solo React |
| Detalle entidad | Sí/parcial | No | Solo React |

**Plan**: no retirar Dash hasta paridad analítica validada + autorización. Luego eliminar `src/dashboard.py`, `assets/style.css`, deps dash/plotly si no usadas, entrypoints/docker/docs.

## 10. Go/No-Go piloto/producción (honesto)

| Área | Criterio | Estado |
|---|---|---|
| Seguridad | Auth/autorización/aislamiento/secrets/TLS/rate limits | **NO-GO/PARCIAL** (visibilidad pública ofertas/demandas por decisión; JWT localStorage; TLS/secrets manager externos pendientes) |
| Datos | Procedencia/privacidad/calidad/backups/datos reales piloto | **NO-GO** (demo/sintético mayoritario; procedencia estructurada pendiente) |
| Operación | Postgres/workers/jobs/recovery/monitorización/alertas | **PARCIAL/BLOQUEADO** |
| Infraestructura | Dominio/TLS/deploy/secret manager/persistencia/backups | **BLOQUEADO EXTERNO** |
| Producto | Flujos completos, React principal, a11y, E2E, L1 | **PARCIAL** |
| Evidencia utilidad | Piloto/usuarios reales/operaciones reales/feedback/métricas validadas | **NO-GO** (no hay piloto real) |

**Conclusión**: apto para **staging/demo controlada**; **no apto para producción validada ni evidencia comercial** sin piloto real, hardening seguridad, procedencia estructurada y operaciones externas.

## 11. Bloqueos externos

- Dominio/TLS/secret manager.
- Postgres gestionado/backups/restore/Sentry/Grafana.
- Actores y datos reales autorizados para piloto.
- Descargas manuales MAPA DOP/IGP y BDOTLE 282.
- Acceso a `juandelaf1/POOLAR_ECOSYSTEM_GOVERNANCE` para incorporar spec (repo no en workspace).
- Decisión de producto sobre visibilidad pública marketplace vs privado.

## 12. Inventario de cambios pendientes de commit (no commit/push)

### Modificados
`README.md`, `docs/VISION_Y_BACKLOG.md`, `frontend/package-lock.json`, `frontend/package.json`, `frontend/src/App.tsx`, `frontend/src/components/AppLayout.tsx`, `frontend/src/components/MapView.tsx`, `frontend/src/index.css`, `frontend/src/lib/services.ts`, `frontend/src/pages/DashboardPage.tsx`, `frontend/src/pages/DemandasPage.tsx`, `frontend/src/pages/LoginPage.tsx`, `frontend/src/pages/MapPage.tsx`, `frontend/src/pages/MatchesPage.tsx`, `frontend/src/pages/OfertasPage.tsx`, `frontend/src/pages/RegisterPage.tsx`, `frontend/vite.config.ts`, `frontend/vitest.config.ts`, `src/api/main.py`, `src/api/routes/demandas.py`, `src/api/routes/matches.py`, `src/api/routes/ofertas.py`, `src/dashboard.py`, `src/database.py`, `src/matching/engine.py`, `src/matching/jobs.py`, `tests/test_prod_hardening.py`.

### Untracked relevantes
`.dash_pid`, `.preview_pid`, `.preview_pid2`, `_visual_review/`, `assets/`, `docker-compose.staging.override.yml`, `docs/DATASET_CALIBRADO.md`, `docs/ENRUTA_PRODUCT_UI_SPEC.md`, `docs/JWT_SECURITY_AUDIT.md`, `docs/PHASE4_CONSOLIDATION_REPORT.md`, `docs/PHASE5_PRODUCTION_HARDENING_AUDIT.md`, `frontend/src/components/DemoBanner.tsx`, `frontend/src/pages/AnalyticsPage.tsx`, `frontend/src/pages/DemandaDetailPage.tsx`, `frontend/src/pages/OfertaDetailPage.tsx`, `frontend/src/pages/OperacionesPage.tsx`, `scripts/generate_calibrated_dataset.py`, `src/api/routes/analytics.py`, `src/api/routes/geo.py`.

**Nota**: revisar antes de stagear; excluir artefactos locales (`.dash_pid`, `.preview_pid*`, `_visual_review/`) salvo decisión explícita. Separar en PRs/commits lógicos.

## 13. Validación ejecutada en esta sesión

```bash
python -m ruff check src tests         # All checks passed
python -m pytest -q                    # 29 passed
cd frontend && npm run build           # OK
cd frontend && npm run test -- --run   # 2 passed
```
