# ENRUTA — Especificación de producto, UX/UI y arquitectura de interfaz

> **Estado del documento**: Propuesta de especificación (no aprobada).  
> **Fecha**: 2026-11-27  
> **Alcance**: Auditoría + especificación. **No se implementa frontend/backend en esta tarea.**  
> **Destino previsto**: integrar en `juandelaf1/POOLAR_ECOSYSTEM_GOVERNANCE` como ficha de producto/interfaz de EnRuta. Este repo no contiene ese repositorio central; este documento se entrega en `docs/ENRUTA_PRODUCT_UI_SPEC.md` para su traslado/integración.

---

## 1. Resumen ejecutivo

EnRuta es un proyecto de **coordinación logística rural** con backend FastAPI, persistencia SQLite/Postgres-compatible, motor de matching, cálculos geográficos (Haversine/OSRM), integración meteorológica (WeatherClient/SkyCast/AEMET/OWM), estimaciones heurísticas de coste/CO₂ y dos superficies de interfaz en el repo: **Dash** (`src/dashboard.py`) y **React+Vite** (`frontend/`).

**Recomendación principal**: evolucionar la plataforma **React+FastAPI** como interfaz principal de producto, con experiencia mobile-first para productor/transportista y vista de coordinación para operador/admin. Mantener Dash solo como herramienta interna/legada temporal si aporta valor, con criterio de retirada. No crear más frontends paralelos.

**Limitación crítica**: los datos operativos actuales son mayoritariamente **demo/sintéticos** (seed 42) sobre base municipal real/curada; no hay evidencia de usuarios/operaciones reales activas. La UI debe etiquetar procedencia y evitar presentar simulaciones como actividad real.

---

## 2. Auditoría del proyecto existente

### 2.1 Fuentes inspeccionadas

- Documentación: `README.md`, `docs/PRODUCTION_ROADMAP.md`, `docs/VISION_Y_BACKLOG.md`, `docs/TECH_DECISIONS.md`, `docs/CONTRATO_LOGISTICO_POOLAR.md`, `docs/SKYCAST_INTEGRATION.md`, `docs/DATASET_CALIBRADO.md`, `docs/PILOT_GO_NO_GO.md`.
- Backend: `src/api/main.py`, rutas `auth/ofertas/demandas/matches/weather/geo/analytics`, `src/api/models.py`, `src/database.py`, `src/matching/*`, `src/pricing.py`, `src/geo/engine.py`, `src/weather/client.py`, `src/provenance.py`.
- Frontend React: `frontend/src/App.tsx`, páginas, componentes, servicios, auth, tipos, `package.json`.
- Dashboard Dash: `src/dashboard.py`, `assets/style.css`.
- Tests: `tests/test_contract_health.py`, `test_evaluate_contract.py`, `test_m2m.py`, `test_prod_hardening.py`, `test_security_p0.py`.
- Contrato OpenAPI: `docs/openapi.json`.

### 2.2 Clasificación de funcionalidades

| Área | Estado | Evidencia | Notas |
|---|---|---|---|
| API FastAPI base (`/health`, `/ready`, `/`) | **Implementada** | `src/api/main.py`, tests health/prod hardening | `/ready` comprueba DB. |
| Auth JWT (register/login/me/logout/refresh) | **Implementada/parcial** | rutas auth, modelos, tests P0 | Revocación por `token_version`; blacklist distribuida/refresh-token estricto pendiente según roadmap. |
| CRUD ofertas/demandas | **Implementada** | rutas ofertas/demandas, UI React | Scoping por rol/usuario según implementación; validar permisos por caso antes de exponer públicamente. |
| Matching engine (detour/score/capacidad/urgencia) | **Implementada** | `src/matching/engine.py`, `/matches`, `/matches/run` | Score heurístico; no optimización global. |
| Matching async/jobs (`match_runs`, worker) | **Implementada** | `src/matching/jobs.py`, rutas matches, migraciones | `POST /matches/run` sensible; en prod deshabilitado por defecto salvo admin/config. |
| Evaluación stateless `/matches/evaluate` | **Implementada** | ruta matches, tests contrato | Contrato L1; no persiste. Auth usuario o m2m scope `logistics:evaluate`. |
| Distancia Haversine | **Implementada** | `src/geo/engine.py` | Aproximación geodésica, no carretera. |
| Ruta OSRM (distancia/duración) con fallback Haversine | **Implementada/parcial** | `src/geo/engine.py` | Depende de OSRM público por defecto; sin SLA. Fallback marca fuente `haversine`. |
| Meteorología (OWM/AEMET/SkyCast provider) | **Implementada/parcial** | `src/weather/client.py`, rutas weather, docs SkyCast | Integración por contrato/provider; disponibilidad depende de config/servicio externo. |
| Costes/CO₂ heurísticos | **Implementada (estimación)** | `src/pricing.py`, matching, UI | No son presupuesto ni medición real. |
| Procedencia/provenance | **Parcial** | `src/provenance.py`, campos `procedencia` en API, `docs/DATASET_CALIBRADO.md` | Existe etiquetado básico; modelo estructurado `real_node/calibrated_synthetic` propuesto, no migrado completamente a BD. |
| Persistencia SQLite dev / compat Postgres | **Implementada/parcial** | `src/database.py`, Alembic, CI postgres | Compatibilidad cross-db trabajada; despliegue Postgres gestionado/operación prod pendiente. |
| Dashboard Dash | **Implementada (legado/interno)** | `src/dashboard.py`, `assets/style.css` | Funcional para analítica; no integrado con RBAC de plataforma de forma equivalente. |
| Frontend React+Vite | **Implementada/parcial (en worktree)** | `frontend/` | Tiene login/registro, dashboard, ofertas, demandas, matches, mapa, analítica. Cambios recientes no commiteados; requiere revisión visual/QA y endurecimiento. |
| Geocodificación | **Parcial** | `src/api/routes/geo.py`, UI ofertas/demandas | Usa Nominatim por proxy backend; adecuado para demo/dev, revisar política de uso/rate/caché para prod. |
| Publicación de necesidad/capacidad por usuarios reales | **Parcial** | rutas y UI existen | Falta validación de flujo real de piloto, permisos finos, estados operativos, trazabilidad completa. |
| Seguimiento GPS, contratación, pagos, SLA real | **No implementada** | no evidencia en rutas/modelos | Fuera del estado actual; no prometer. |
| Integración funcional con POOLAR | **Planteada/parcial documental** | `docs/CONTRATO_LOGISTICO_POOLAR.md` | Contrato L1/evaluate existe; integración producto/ecosistema no cerrada. |
| Datos reales operativos | **No implementada** | DB local, docs piloto | Datos demo/sintéticos; base municipal real/curada. |

### 2.3 Hallazgos clave

- **Dos interfaces**: Dash y React coexisten. React es la mejor base de producto; Dash es útil como interno/legado.
- **Contrato API real**: existe OpenAPI y endpoints útiles, pero la UI debe consumir solo capacidades reales.
- **Riesgo de confusión de datos**: pricing/CO₂/matching son estimaciones; rutas OSRM pueden caer a Haversine; clima depende de proveedor.
- **Estado worktree**: hay cambios recientes no commiteados (migración React analítica, geo, fixes, docs). La especificación debe describir el estado objetivo y el estado actual observado.

---

## 3. Identidad del producto

### 3.1 Posicionamiento

**EnRuta — Coordinación logística rural**

Plataforma digital para conectar necesidades de transporte de productores rurales con capacidad disponible de transportistas, con apoyo de mapa, rutas, condiciones meteorológicas y estimaciones orientativas.

### 3.2 Propuesta de valor

- Reducir la fricción para encontrar transporte compatible.
- Aprovechar viajes/capacidad disponible.
- Dar visibilidad territorial simple (origen, destino, cobertura, desvío).
- Apoyar decisiones con estimaciones transparentes, no con promesas.

### 3.3 Lo que EnRuta no es

- No es un ERP logístico completo.
- No es una app de tracking GPS en tiempo real (hoy).
- No es un marketplace con pagos/contratación cerrada (hoy).
- No es una app meteorológica.
- No es un dashboard técnico para expertos en datos.

### 3.4 Público objetivo

| Perfil | Necesidad principal | Capacidad digital | Objetivo UX |
|---|---|---|---|
| Productor | Mover producto desde origen rural a destino | Baja/media | Publicar necesidad en pocos pasos, entender opciones y coste orientativo. |
| Transportista | Aprovechar capacidad/ruta disponible | Media | Publicar disponibilidad, ver coincidencias compatibles, decidir rápido. |
| Operador/Administrador | Supervisar, coordinar, analizar cobertura | Media/alta | Ver estado global, filtrar, detectar oportunidades, operar con trazabilidad. |

> **Autenticación/permisos**: existe auth JWT y roles (`productor`, `transportista`, `ambos`, `admin`) en backend/UI actual. Falta madurar RBAC fino, auditoría operativa completa y flujos de alta/verificación para piloto real.

---

## 4. Principios de experiencia de usuario

1. **Mobile-first**: diseñar primero para móvil; escritorio amplía, no complica.
2. **Lenguaje cotidiano**: evitar Haversine/API/matching/heurística en UI de usuario final.
3. **Mapa con propósito**: el mapa ayuda a decidir, no decora.
4. **Transparencia**: marcar estimado, simulado, real, fuente externa.
5. **Pocos pasos**: publicar necesidad/capacidad en flujo guiado.
6. **Confianza rural**: tono cercano, claro, sin jerga corporativa.
7. **Sin datos ficticios presentados como reales**: toda demo debe estar etiquetada.
8. **Accesibilidad**: contraste AA, objetivos táctiles, foco visible, texto legible, no depender solo de color.

### 4.1 Microcopy (traducción)

| Técnico/interno | UI usuario |
|---|---|
| Haversine | Distancia aproximada en línea recta |
| OSRM route | Ruta por carretera estimada |
| Matching score | Compatibilidad |
| Detour | Desvío estimado |
| Heuristic cost | Coste orientativo |
| CO2 estimate | Emisiones estimadas |
| Synthetic/demo data | Datos de demostración |
| Hazard level | Condiciones meteorológicas |

---

## 5. Dirección visual (propuesta)

### 5.1 Concepto

**Rural Mobility & Logistics Marketplace**: cercano, territorial, útil, confiable.

### 5.2 Personalidad

Cercanía, confianza, utilidad, claridad, cooperación, eficiencia, conexión con el territorio.

### 5.3 Paleta propuesta (HEX)

| Token | HEX | Uso | Nota contraste |
|---|---|---|---|
| `forest-900` | `#1E3F2B` | Marca, headers, CTA primario oscuro | Texto blanco: OK |
| `forest-700` | `#2D5A3D` | Primario | Texto blanco: OK |
| `sage-500` | `#5F8A6B` | Acentos positivos verificados | Usar con cuidado en texto pequeño |
| `sage-100` | `#E7F1EA` | Fondos suaves | Fondo, no texto principal |
| `sand-100` | `#F5F1E8` | Fondo cálido/territorio | Fondo |
| `offwhite` | `#FBFCFA` | Superficies | Fondo |
| `slate-900` | `#1F2D26` | Texto principal | Sobre offwhite: OK |
| `slate-600` | `#5F7267` | Texto secundario | Verificar tamaño/AA |
| `amber-600` | `#C97A3A` | Aviso/atención | No usar como éxito |
| `red-600` | `#B84A3A` | Error/incidencia | Texto blanco: OK |
| `sky-700` | `#3D7A8C` | Información/mapa secundario | Uso limitado |

**Reglas**: el verde no indica “éxito” si no está verificado; usar icono+texto para estados; no saturar pantallas con verde.

### 5.4 Tipografía y layout

- Tipografía: sans legible (Inter/Source Sans 3/system-ui). Evitar display decorativa.
- Escala: 14/16/18/20/24/32 con jerarquía clara.
- Bordes: 12–16px. Sombras suaves. Espaciado 8px grid.
- Componentes: tarjetas, chips de estado, botones grandes, formularios por pasos, bottom sheet en móvil.

### 5.5 Componentes clave

- Tarjeta necesidad/oferta (origen, destino, fecha/ventana, carga/capacidad, estado).
- Tarjeta compatibilidad (compatibilidad, desvío estimado, coste orientativo, clima).
- Mapa con marcadores agrupados, leyenda simple, filtro por capa.
- Selector origen/destino con geocodificación asistida y confirmación de coordenadas.
- Bloque de transparencia: “Estimación”, “Fuente”, “Última actualización”.

---

## 6. Arquitectura de información y navegación

### 6.1 Navegación propuesta

**Móvil (bottom nav / simple):** Inicio, Explorar, Publicar, Mis envíos/rutas, Perfil.  
**Escritorio:** sidebar/topbar con mismas áreas + Panel coordinación (solo operador/admin).

### 6.2 Mapa de áreas

| Área | Usuario principal | Objetivo | Estado backend actual |
|---|---|---|---|
| Inicio | Todos | Elegir tarea rápidamente | Parcial (React dashboard existe) |
| Explorar transporte | Productor/Transportista | Encontrar oportunidades | Parcial (ofertas/demandas/matches/mapa) |
| Publicar necesidad | Productor | Crear demanda | Parcial |
| Publicar capacidad | Transportista | Crear oferta | Parcial |
| Detalle oportunidad | Todos | Decidir/aceptar | Parcial |
| Mapa territorial | Todos | Entender cobertura/rutas | Parcial |
| Mis actividad | Usuario autenticado | Seguimiento simple | Parcial |
| Panel coordinación | Operador/Admin | Supervisar y recalcular | Parcial (analytics/admin, runs) |

---

## 7. Especificación de pantallas

### A. Inicio

- **Objetivo**: elegir camino en <10s.
- **Contenido**: 3 acciones: “Necesito transportar”, “Tengo capacidad”, “Coordino logística”.
- **Estados**: sin sesión (CTA login/registro), con sesión (resumen según rol).
- **Datos reales hoy**: auth, conteos básicos, analytics overview.
- **No mostrar**: métricas de negocio reales inexistentes.

### B. Explorar transporte

- **Layout móvil**: toggle Lista/Mapa; filtros en bottom sheet.
- **Layout escritorio**: mapa + lista lateral.
- **Filtros**: origen, destino, radio/km, fecha, tipo carga (si existe), solo compatibles.
- **Tarjeta resultado**: origen→destino, distancia/ruta estimada, desvío, coste orientativo, etiqueta de procedencia.
- **Vacío**: “No hay coincidencias ahora. Prueba ampliar la zona o la fecha.”
- **Dependencia**: endpoints ofertas/demandas/matches; matching/evaluate si se usa flujo stateless.

### C. Publicar necesidad (productor)

- **Flujo guiado**: 1) Qué transportas 2) Origen/destino 3) Cuándo 4) Detalles 5) Revisar.
- **Campos actuales**: localidad/lat/lon origen-destino, kg, producto, urgente, ventana/fecha según modelo actual.
- **Campos propuestos (no implementados)**: tipo embalaje, condiciones especiales, rango horario, precio objetivo, contacto preferente, foto opcional.
- **UX**: geocodificación asistida + confirmación en mapa; validación clara.

### D. Publicar capacidad (transportista)

- **Flujo guiado**: 1) Ruta/origen-destino 2) Capacidad 3) Disponibilidad 4) Vehículo/condiciones 5) Revisar.
- **Campos actuales**: origen/destino, fecha, capacidad kg, precio sugerido.
- **Propuestos**: tipo vehículo, volumen m3, temperatura, horarios, frecuencia, restricciones.
- **No asumir**: GPS tracking, contrato, pago.

### E. Detalle de oportunidad

- **Bloques**: resumen, ruta/mapa, compatibilidad, coste/emisiones estimadas, clima relevante, estado, acciones.
- **Acciones por rol**: productor/transportista puede aceptar/expresar interés según backend; admin puede revisar.
- **Transparencia**: mostrar fuente de ruta (`OSRM`/`aproximada`), procedencia dato, “estimación orientativa”.

### F. Mapa territorial

- **Capas**: necesidades, ofertas, coincidencias, rutas seleccionadas.
- **Controles**: filtros, leyenda, agrupación (cluster) por zoom, enfoque municipio.
- **Rendimiento**: limitar marcadores, paginar/listar, clusterizar.
- **No hacer**: mostrar capa si no hay dato real.

### G. Panel de coordinación (operador/admin)

- **Vistas**: cola de necesidades/ofertas, matches, runs, analítica territorial, alertas de datos estimados.
- **Acciones reales posibles**: recalcular matches (según permisos/config), ver runs, consultar analítica.
- **Propuesto**: estados operativos (pendiente, contactado, en curso, completado, cancelado), asignación, notas, exportación.
- **Prohibido**: métricas ficticias de operaciones reales.

---

## 8. Flujos de usuario

### 8.1 Productor publica necesidad
1. Entra en Inicio → “Necesito transportar”.
2. Completa formulario guiado.
3. Sistema geocodifica/confirma ubicación.
4. Guarda necesidad (API).
5. Ve coincidencias potenciales / estado “Buscando transporte compatible”.

### 8.2 Transportista publica capacidad
1. “Tengo capacidad”.
2. Define ruta, capacidad, fecha.
3. Guarda oferta.
4. Ve necesidades compatibles.

### 8.3 Operador revisa coordinación
1. Entra a Panel coordinación.
2. Filtra por zona/estado/fecha.
3. Revisa coincidencias y rutas.
4. Lanza recálculo si procede (admin/config).
5. Registra seguimiento (propuesto).

### 8.4 Estados vacíos/error/carga
- Carga: skeletons, no spinner bloqueante largo.
- Vacío: explicación + siguiente acción.
- Error: mensaje humano + reintentar; detalle técnico solo en logs/dev.
- Degradación: si OSRM/SkyCast falla, mostrar “estimación aproximada/no disponible” con etiqueta.

---

## 9. Funcionalidades geográficas y logísticas

### 9.1 Distancias y rutas

| Tipo | Fuente actual | UI label | Precaución |
|---|---|---|---|
| Aproximada línea recta | Haversine (`src/geo/engine.py`) | “Distancia aproximada” | No llamar carretera. |
| Ruta por carretera | OSRM `distance_km/duration_min` | “Ruta estimada por carretera” | Dependencia externa; puede fallar. |
| Fallback | Haversine*1.5 duración aproximada | “Estimación aproximada” | Etiquetar claramente. |

### 9.2 Meteorología

- Mostrar solo cuando proveedor responda. Etiquetar fuente/procedencia.
- Uso: aviso contextual en detalle/ruta (“Condiciones meteorológicas a revisar”).
- No duplicar lógica SkyCast; consumir endpoint/contrato existente.

### 9.3 Costes y emisiones

- Mostrar como “Coste orientativo” y “Emisiones estimadas”.
- Explicar supuestos breves: distancia, kg, desvío, tarifa heurística.
- Nunca “precio final”, “factura”, “CO₂ real medido”.

---

## 10. Arquitectura tecnológica

### 10.1 Estado actual

- **Backend**: FastAPI, SQLite dev, Alembic, Pydantic, JWT, rate limit, audit opcional.
- **Geo**: Haversine + OSRM público por defecto.
- **Clima**: WeatherClient (OWM/AEMET/SkyCast).
- **Frontend**: React 19 + Vite + TS + Tailwind 4 + React Query + RHF/Zod + MapLibre; Dash legacy.
- **Tests**: pytest para contrato/health/m2m/prod hardening/security P0; frontend tiene Vitest/Playwright config.

### 10.2 Recomendación

| Opción | Recomendación | Justificación |
|---|---|---|
| Evolucionar React existente | **Recomendada** | Ya existe, alineada con producto, mobile-first, RBAC, API, mapas. Menor coste que reconstruir. |
| Evolucionar Dash | No como producto principal | Bueno para analítica interna rápida; limitado para marketplace mobile-first y flujos por rol. |
| Refactor progresivo | **Sí, dentro de React** | Limpiar deuda, componentes, tipos, estados, pruebas, docs. |
| Migración a otro framework | No | No justificada. |

### 10.3 Arquitectura objetivo

- **Backend**: mantiene lógica de negocio, matching, pricing, integraciones, persistencia.
- **Frontend**: consume OpenAPI/tipos, sin reglas de negocio críticas duplicadas.
- **Contratos**: OpenAPI para UI; contrato logístico L1 para integraciones.
- **Mapas**: MapLibre ya presente; mantener salvo necesidad simple que justifique Leaflet. No cambiar por moda.
- **PWA**: fase posterior; primero responsive + installable básico, offline no completo hasta definir caché/sync.

### 10.4 Librerías/decisiones

- Mantener React Query, RHF, Zod, Tailwind.
- Recharts aceptable para analítica MVP; evaluar ECharts/Visx si crece complejidad.
- Cliente API generado desde OpenAPI: **propuesto** (ya hay `openapi-typescript`/scripts); consolidar.
- Evitar dependencias de pago.

---

## 11. Integraciones y dependencias

| Sistema | Tipo | Estado | Riesgo | Mitigación UI |
|---|---|---|---|---|
| OSRM público | Ruta externa | Implementado con fallback | Sin SLA, latencia/caída | Etiquetar fuente, fallback, timeout, caché. |
| SkyCast/OWM/AEMET | Clima | Parcial/provider | Disponibilidad/config | Mostrar “no disponible” sin bloquear flujo. |
| Nominatim | Geocodificación | Parcial | Política uso/rate | Proxy backend, caché, alternativa futura. |
| POOLAR | Ecosistema | Documental/parcial | Contrato/integración incompleta | No asumir integración operativa. |
| SQLite/Postgres | Persistencia | Dev/compat | Operación prod | Transparencia entorno; no exponer como limitación confusa al usuario final. |

---

## 12. Datos, madurez y transparencia

### 12.1 Realidad actual (verificar antes de publicar cifras)

- Base municipal: real/curada (según docs/proyecto).
- Actores/ofertas/demandas/matches: mayoritariamente sintéticos/demo (seed 42 en pipeline histórico).
- BD local inspeccionada: contiene datos de demo; no evidencia de actividad real de marketplace.

### 12.2 Etiquetado obligatorio en UI

Cada entidad/vista relevante debe exponer, cuando aplique:
- `Origen del dato`: Real / Demostración / Simulado / Estimado / Fuente externa.
- `Fuente`: p.ej. base municipal, OSRM, proveedor clima, generador calibrado.
- `Actualizado`: timestamp.

### 12.3 Prohibiciones

- No mostrar “usuarios registrados activos”, “operaciones completadas”, “ahorros reales” si no existen.
- No presentar estimaciones como facturas/emisiones medidas.
- No ocultar que el entorno es demo/piloto.

---

## 13. Roadmap propuesto

| Fase | Objetivo | Incluye | Depende de backend/datos | Criterio salida |
|---|---|---|---|---|
| Fase 0 - Auditoría y contratos | Alinear producto con realidad | Inventario endpoints, RBAC, procedencia, UX copy, deuda UI | Ninguno nuevo | Spec aprobada + backlog priorizado |
| Fase 1 - MVP experiencia | Flujo núcleo usable | Inicio, explorar, publicar necesidad/capacidad, detalle, mapa, móvil | Endpoints actuales + ajustes menores | Usuarios de prueba completan flujos sin ayuda |
| Fase 2 - Coordinación | Operación básica | Estados, panel coordinación, runs, alertas clima/ruta, mejor trazabilidad | Modelo estados + permisos | Operador puede gestionar ciclo básico |
| Fase 3 - Inteligencia logística | Mejor decisión | Agrupación, escenarios coste/emisiones, optimización rutas | Datos/calibración/algoritmos | Escenarios explicables y etiquetados |
| Fase 4 - Ecosistema | Integración y escala | Contratos POOLAR, PWA, piloto real, observabilidad producto | Acuerdos/piloto/infra | Piloto real con datos trazables |

---

## 14. Riesgos y limitaciones

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Datos demo confundidos con reales | Alto | Etiquetado de procedencia y banners de entorno. |
| OSRM público sin SLA | Medio/alto | Fallback, timeout, caché, proveedor configurable. |
| Estimaciones coste/CO₂ malinterpretadas | Alto | Copy “orientativo/estimado”, supuestos visibles. |
| Complejidad para usuarios rurales | Alto | Mobile-first, formularios guiados, lenguaje simple. |
| Dos frontends divergentes | Medio | Política de interfaz principal + retirada planificada de Dash. |
| Integración POOLAR asumida | Medio | Contratos y estados reales; no prometer. |
| Geocodificación externa | Medio | Proxy, rate limit, caché, revisión legal/ToS. |

---

## 15. Decisiones pendientes (propuestas)

1. **Interfaz principal**: React+FastAPI como producto; Dash legado/interno. *Propuesta, pendiente aprobación.*
2. **Modelo de estados operativos**: definir ciclo de vida necesidad/oferta/match.
3. **Procedencia estructurada en BD**: aplicar esquema `real_node/calibrated_synthetic` (ver `docs/DATASET_CALIBRADO.md`).
4. **Estrategia mapa**: mantener MapLibre; no introducir Leaflet salvo justificación fuerte.
5. **PWA**: solo tras MVP estable y política offline.
6. **Piloto real**: criterios y responsables en `docs/PILOT_GO_NO_GO.md`.

---

## 16. Política transversal: continuidad, evolución y saneamiento de interfaces

### 16.1 Principio obligatorio

No crear interfaces nuevas por defecto. Evolucionar las existentes, mantener una interfaz principal clara, y retirar lo obsoleto de forma controlada. Git conserva historial; el repo no debe conservar cementerios de frontends.

### 16.2 Auditoría de interfaz (EnRuta)

| Elemento | Estado | Justificación | Acción |
|---|---|---|---|
| `frontend/` React+Vite+TS | **IMPROVE** | Base de producto correcta, mobile-first posible, ya integrada con API/auth/mapa/analítica. Tiene deuda reciente y cambios no commiteados. | Consolidar como interfaz principal. |
| `src/dashboard.py` Dash | **REPLACE/LEGACY interno** | Útil para analítica interna rápida; no encaja como marketplace mobile-first con RBAC producto. | Mantener temporalmente solo interno; no invertir como UI principal; retirar cuando React cubra casos. |
| `assets/style.css` (Dash) | **KEEP (mientras Dash vivo)** | Estilo del dashboard legado. | Retirar junto con Dash. |
| `docs/openapi.json` + tipos TS | **IMPROVE** | Contrato útil, pero puede desalinearse. | Automatizar generación/check en CI. |
| Componentes React mapa/geo/forms | **IMPROVE** | Funcionales, pero necesitan QA UX, accesibilidad, tests y consistencia. | Refactor incremental. |
| Duplicación analítica Dash/React | **REFACTOR/REMOVE planificado** | Ya existe analítica en React. | Definir fecha/criterio para retirar Dash. |
| Archivos temporales `_visual_review/`, `.dash_pid` | **REMOVE (local/no commit)** | Artefactos de revisión local. | No commitear; limpiar. |

### 16.3 Alternativas evaluadas

| Alternativa | UX | Mobile | Mapas | Mantenibilidad | Complejidad | Reutilización | Coste | Backend | Veredicto |
|---|---|---|---|---|---|---|---|---|---|
| A. Evolucionar Dash | Media | Baja/media | Media | Media baja a largo plazo | Media | Media | Medio | Buena | No para producto principal |
| B. Refactor progresivo React | Alta | Alta | Alta (MapLibre) | Alta | Media | Alta | Medio | Buena | **Recomendada** |
| C. Migrar a nuevo framework | Incierta | Depende | Depende | Media | Alta | Baja inicial | Alto | Igual | No justificada |

### 16.4 Decisión propuesta

- **Interfaz principal**: React (`frontend/`) + FastAPI.
- **Dash**: legado interno temporal. No recibir nuevas features de producto; solo fixes críticos si se usa internamente.
- **Criterio de retirada Dash**: cuando React cubra KPIs/analítica/rutas/mapa/operación necesarios y haya validación de usuario/admin.
- **Prohibido**: crear `frontend-v2`, `dashboard-new`, copias paralelas permanentes.

### 16.5 Plan de saneamiento (cuando se autorice implementación)

1. Inventariar rutas/componentes usados.
2. Congelar features nuevas en Dash.
3. Cubrir huecos en React.
4. Añadir tests/regresión.
5. Eliminar Dash/assets/docs obsoletas en PR controlado.
6. Actualizar README/CI/deploy.

---

## 17. Entregables y siguientes pasos

### 17.1 Entregado en esta tarea

- Auditoría del estado real (implementado/parcial/propuesto).
- Especificación de producto, UX/UI, pantallas, flujos, visual, arquitectura, integraciones, roadmap, riesgos.
- Política transversal de continuidad/evolución/saneamiento aplicada a EnRuta.
- Recomendación clara: **evolucionar React, Dash legado interno temporal**.

### 17.2 Para integrar en `POOLAR_ECOSYSTEM_GOVERNANCE`

- Copiar este documento como ficha EnRuta en la estructura documental del repo de gobernanza.
- Añadir referencia cruzada desde `README.md` de EnRuta a la ficha central (sin duplicar spec completa).
- Registrar decisiones como “propuestas” hasta aprobación.

### 17.3 Limitación de esta ejecución

- No se modificó `juandelaf1/POOLAR_ECOSYSTEM_GOVERNANCE` porque no está en el workspace local.
- No se implementó frontend/backend adicional en esta tarea de especificación; se documenta el estado observado, incluyendo cambios recientes en worktree si existen.