# EnRuta — Próximos pasos

> Actualizado: 2026-11-30. Registro de cierre de sesión. No sustituye a los reportes de fase.

## Estado resumido

- **Producto**: React+Vite interfaz principal; FastAPI backend; contrato L1 `logistics-l1/0.1` activo.
- **Validación reciente**: `ruff check src tests` OK; **33 tests passed por fichero** (`contract_health+evaluate_contract+m2m`, `prod_hardening`, `security_p0`). La suite completa `pytest -q` en un solo proceso tuvo hang/timeout en entorno sucio; **confirmar en CI/entorno limpio**.
- **Git**: rama `master` divergente con `origin/master` (ahead 2, behind 3 al cierre). No se resolvió divergencia.

## Completado recientemente

- **Fase 6**: auditoría seguridad/visibilidad, JWT, jobs, procedencia, L1, Go/No-Go; test IDOR `accept_match`.
- **Fase 7.1**: endpoints públicos `/ofertas/public`, `/demandas/public` con DTOs resumen (sin `transportista_id`/`productor_id`, coords redondeadas). Endpoints legacy mantenidos y marcados `deprecated` en OpenAPI.
- **Fase 7.4 parcial**: migración Alembic aditiva `d4e5f6a7b8c9_add_provenance_and_audit_tables.py`; campos de procedencia propagados en respuestas públicas.

## Prioridades siguientes

### P0 — Cerrar validación y seguridad básica
1. **CI/pytest limpio**: ejecutar `pytest -q` completo en CI o entorno limpio; investigar hang en un solo proceso.
2. **Política de visibilidad 7.2** (decisión producto): ¿marketplace público solo resumen o detalle autenticado? Definir deprecación/migración de endpoints legacy, actualizar OpenAPI/cliente TS/frontend.
3. **Auth 7.3** (diseño completo, no transición incompleta): comparar localStorage endurecido vs cookies HttpOnly+Secure+SameSite+CSRF vs BFF. Implementar una solución completa con tests de login/refresh/logout/expiración/revocación/CSRF.

### P1 — Procedencia MVP 7.4
4. Normalizar taxonomía canónica: `real`, `demostracion`, `simulado`, `estimado`, `externo`/`desconocido`; mapear valores legacy (`observado/real_node/calibrated_synthetic/sintetico/mixto`).
5. Exponer procedencia consistente en ofertas/demandas/matches/rutas/métricas CO₂/ahorro. No inventar histórico desconocido.
6. Etiquetas UI en listado/detalle/mapa/analytics. Tests contrato OpenAPI.

### P1 — Calidad y operativa piloto
7. **Playwright E2E**: productor, transportista, matching, 401/403/IDOR, visibilidad pública. Fixtures demo.
8. **A11y/QA visual**: teclado/focus/contraste/ARIA/responsive; capturas autenticadas desktop/tablet/móvil.
9. **Postgres staging**: migraciones Alembic, backup/restore, secretos, TLS, monitorización mínima.

### P2 — Producto/integración
10. **MapLibre**: sync lista↔mapa, capas ofertas/demandas/coincidencias, clustering, popup a detalle.
11. **L1 POOLAR**: idempotency/correlation ID explícitos, catálogo errores/warnings, prueba consumidor externo.
12. **Dash legado**: retirar solo tras paridad analítica validada y autorización expresa.

## Bloqueos externos

- Dominio/TLS/secret manager/Postgres gestionado/backups/Sentry/Grafana.
- Datos/usuarios reales autorizados para piloto.
- Descargas manuales MAPA DOP/IGP y BDOTLE 282.
- Acceso a `juandelaf1/POOLAR_ECOSYSTEM_GOVERNANCE`.
- Decisión de producto sobre visibilidad pública marketplace.

## Reglas operativas

- No commit/push sin revisión explícita en fases automatizadas; en esta sesión se realizó commit/push por petición explícita del usuario.
- No resolver divergencia git con operaciones destructivas. Revisar `master` vs `origin/master` antes de merge/rebase.
- Excluir artefactos locales: `.dash_pid`, `.preview_pid*`, `_visual_review/`.
- No exponer métricas/usuarios reales inexistentes; mantener etiquetas demo/estimado.