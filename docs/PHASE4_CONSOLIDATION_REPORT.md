# ENRUTA — Fase 4: Consolidación, seguridad, E2E y preparación para producción

> Fecha: 2026-11-27. Estado: reporte de auditoría/consolidación. No commit/push. No retirada de Dash.

## 1. Auditoría de seguridad y autorización

### Hallazgos

| Área | Hallazgo | Severidad | Estado |
|---|---|---|---|
| `GET /ofertas`, `GET /ofertas/{id}` | **Públicos sin auth** en implementación actual. Tests explícitos lo esperan (`test_security_p0.py`). | Media/Alta (privacidad según contexto) | Documentado; **no cambiado** para no romper contrato/tests sin autorización. |
| `GET /demandas`, `GET /demandas/{id}` | **Públicos sin auth**. | Media/Alta | Documentado; no cambiado. |
| `POST /ofertas`, `POST /demandas` | Requieren auth + rol correcto. OK. | — | OK |
| `GET /matches` | Requiere auth y filtra por usuario (`o.transportista_id = ? OR d.productor_id = ?`). OK. | — | OK |
| `POST /matches/{id}/accept` | Requiere auth y verifica pertenencia al match. OK. | — | OK |
| `POST /matches/run` | Requiere auth; en prod deshabilitado por defecto salvo admin/config. OK. | — | OK |
| `OperacionesPage.tsx` | Filtra por `user.id` en cliente. **No es autorización**; la seguridad depende del backend. | Alta si backend devuelve datos ajenos | Documentado. Hoy el riesgo real es limitado porque endpoints son públicos por diseño actual; debe resolverse con política clara. |
| Detalles oferta/demanda frontend | Usan endpoints por ID; si endpoints son públicos, cualquier usuario autenticado/no autenticado puede ver por ID. | Media | Documentado. |

### Recomendación (requiere decisión/contrato)

1. Definir política: ¿ofertas/demandas son marketplace público o solo para usuarios autenticados?
2. Si privado: añadir `Depends(get_current_user_dep)` a list/get y ajustar tests/contrato.
3. Si marketplace autenticado: requerir auth pero permitir lectura global; mantener scoping solo en “Mis operaciones”.
4. Añadir pruebas de autorización por recurso (IDOR) para endpoints sensibles.

## 2. Revisión JWT

- Ver `docs/JWT_SECURITY_AUDIT.md`. 
- Estado actual: Bearer en `localStorage` (`enruta_token`), interceptor 401 limpia sesión. Riesgo principal: XSS.
- Recomendación: corto plazo CSP/XSS hardening; medio plazo cookies HttpOnly+Secure+SameSite+CSRF o BFF. No cambio backend a ciegas.

## 3. Mejoras MapLibre

- **Ya existente**: puntos/líneas, leyenda, popups, nota de coords, ajuste de bounds.
- **Pendiente**: selección bidireccional lista↔mapa, resaltado seleccionado, capa diferenciada por tipo/coincidencia, popups con acción a detalle, agrupación/clustering, manejo explícito de elementos sin coords.
- No se inventan coordenadas. Fallbacks de ruta deben etiquetarse cuando se expongan.

## 4. Validación de jobs asíncronos

- `src/matching/jobs.py`: añadido manejo de runs `running` stale (`ENRUTA_MATCH_RUN_STALE_SECONDS`, default 300). Marca stale como `failed` con `error='stale_running'` antes de reutilizar scope.
- Test añadido: `tests/test_prod_hardening.py::test_stale_running_match_run_is_marked_failed` — **PASS**.
- Pendiente: pruebas de carrera concurrente, lock DB, ejecución larga legítima, reintento/recovery explícito. No se cambiaron contratos.

## 5. Resultados de pruebas

```bash
python -m ruff check src tests                 # All checks passed
python -m pytest -q                            # 28 passed (+ 1 stale test añadido = 29 expected; ejecutar suite completa)
cd frontend && npm run build                   # OK
cd frontend && npm run test -- --run           # 2 passed (vitest)
```

> Nota: en esta fase se añadió `test_stale_running_match_run_is_marked_failed`; al ejecutar suite completa debe contarse. Playwright E2E autenticado pendiente.

## 6. Revisión de procedencia

- UI muestra banner demo global y procedencia cuando API la expone (`procedencia` en ofertas/demandas/matches).
- Costes/CO₂/ahorros/desvíos etiquetados como estimados/orientativos.
- `real_node/calibrated_synthetic` diseñados en `docs/DATASET_CALIBRADO.md`; **no expuestos de forma estructurada en contratos actuales**. No se inventan etiquetas.

## 7. Matriz de paridad React-Dash

| Función | React | Dash | Clasificación | Acción |
|---|---|---|---|---|
| KPIs globales | Sí | Sí | Cubierta en React | Mantener React |
| Gráficas provincia/tipo/scores/rutas/CO₂ | Sí | Sí | Cubierta | Mantener React |
| Mapa actividad | Sí (MapLibre) | Sí (Plotly) | Parcial | Mejorar React; Dash legado |
| Tabla matches | Sí | Sí | Cubierta | React |
| Auth/RBAC | Sí | No | Solo React | React |
| CRUD ofertas/demandas | Sí | No | Solo React | React |
| Detalle oferta/demanda/match | Sí/parcial | No | Solo React | React |
| Matching async/runs | Sí | No | Solo React | React |
| Analytics role-aware | Sí | Parcial | Mejor en React | React |
| Export/reporting avanzado | No | No | Pendiente | Evaluar necesidad |

## 8. Inventario candidato a retirada (no ejecutar sin autorización)

| Elemento | Motivo | Precondición |
|---|---|---|
| `src/dashboard.py` | Legado; producto en React | Paridad validada + autorización |
| `assets/style.css` | Estilos Dash | Retirar con Dash |
| Dependencia `dash`, `plotly` (si no usadas) | Legado | Verificar imports/usos |
| Scripts/entrypoints Dash | Legado | Actualizar docs/docker/CI |
| `_visual_review/`, `.dash_pid` | Artefactos locales | No commitear; limpiar local |

## 9. Deuda técnica restante

- E2E Playwright autenticado (productor/transportista/matching/errores).
- A11y completa WCAG/foco/teclado/ARIA.
- Mapa bidireccional y capa coincidencias.
- Autorización backend para recursos por propietario/rol (decisión de producto).
- Migración auth a cookies HttpOnly/CSRF.
- Procedencia estructurada en BD/contratos.
- Limpieza final Dash tras paridad validada.
- Separar worktree en commits lógicos.

## 10. Criterios de aceptación (estado)

| Criterio | Estado |
|---|---|
| Usuarios solo consultan recursos permitidos | **Parcial/Riesgo documentado** (list/detail ofertas/demandas públicos por diseño actual) |
| Estrategia seguridad sesión documentada | **Sí** (`docs/JWT_SECURITY_AUDIT.md`) |
| Mapa interacción bidireccional | **Parcial** |
| Matching async robusto | **Mejorado** (stale handling + test); faltan pruebas concurrencia |
| Sin estados operativos inventados | **Sí** |
| Datos demo/estimados identificados | **Parcial** (banner + procedencia donde existe) |
| E2E productor/transportista | **Pendiente** |
| QA visual/a11y | **Parcial** |
| Paridad React-Dash documentada | **Sí** |
| Sin redundancias innecesarias | **Parcial** (Dash aún presente, justificado) |
