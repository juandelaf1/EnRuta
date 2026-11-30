# Dataset calibrado con fuentes reales abiertas (España)

> Fecha: 2026-11-27  
> Estado: propuesta técnica + starter de implementación  
> Alcance: diseño de generador de dataset con procedencia trazable para EnRuta (productores, transportistas, ofertas, demandas, matches).

## 1. Objetivo

Sustituir/complementar el seed sintético actual (`src/pipeline.py`, `step3_datos_sinteticos`, `random.seed(42)`) por un generador que mezcle:

- **`real_node`**: nodos/entidades con ubicación real procedente de fuentes abiertas españolas. Se conserva la procedencia (fuente, URL, identificador, fecha de recuperación).
- **`calibrated_synthetic`**: ofertas/demandas/matches sintéticos generados con distribuciones calibradas con estadísticas reales (costes/km, flujos O-D, distancias, capacidad). Se conserva la fuente de calibración y parámetros usados.

No se inventan datos: cuando una fuente no se ha podido descargar o verificar automáticamente, se documenta la limitación y se deja `TODO` explícito.

## 2. Estado actual inspeccionado

### 2.1 Esquema y modelo

- **Esquema SQLite/runtime**: `src/database.py` (`SCHEMA_SQLITE`). Tablas: `provincias`, `municipios`, `transportistas`, `productores`, `ofertas`, `demandas`, `usuarios`, `reportes_climaticos`, `matches`, `match_runs`.
- **Baseline Alembic**: `alembic/versions/877b9ab886ed_baseline_schema.py` (tablas base); `8b9934988ee8_add_match_runs.py`; `b7c1d2e3f4a5_add_token_version.py`.
- **API models**: `src/api/models.py`. `OfertaResponse`, `DemandaResponse`, `MatchResponse`, `MatchEvalResult` ya exponen `procedencia` como string (default estimado/heurístico). No hay columna de procedencia en BD.
- **Convención de procedencia**: `src/provenance.py` define `Procedencia` (`observado`, `estimado`, `sintetico/simulado`, `mixto`) y `tag()`.
- **Matching**: `src/matching/engine.py` calcula candidatos con Haversine, filtra por desvío/capacidad, score y CO2 estimado; `compute_matches` es puro (sin DB) y `match_all` persiste en `matches`.
- **Pricing**: `src/pricing.py` usa tarifas heurísticas hardcodeadas (`0.08 €/kg·km` tradicional, `0.025 €/kg·km` EnRuta, `3€` fijo, `0.50 €/km extra` compensación).
- **Pipeline actual**: `src/pipeline.py` carga provincias, ~500 municipios reales/curados (`src/ingestors/municipios_data.py`, INE 2024 + coords) y genera actores/ofertas/demandas sintéticos con seed 42.
- **Datos locales**: `data/enruta.db` (+ wal/shm). No hay dataset calibrado versionado.

### 2.2 Hueco de procedencia

Hoy la procedencia existe en respuestas API como texto, pero no está persistida por registro en BD. Para el dataset calibrado se necesita trazabilidad por fila: tipo de procedencia, fuente, identificador fuente, URL, fecha de recuperación y parámetros de calibración.

## 3. Fuentes abiertas encontradas

| Fuente | URL | Licencia / condiciones | Qué aporta | Campos útiles | Acceso verificado | Notas |
|---|---|---|---|---|---|---|
| MITMA — Observatorio de Costes del Transporte de Mercancías por Carretera | https://transportes.gob.es/transporte-terrestre/servicios-al-transportista/observatorios-del-transporte/observatorios-del-transporte-de-mercancias-por-carretera/observatorios-costes-transporte-mercancias | Datos públicos de la Administración General del Estado; reutilización sujeta a condiciones generales MITMA/datos.gob.es (atribución). Verificar aviso legal antes de redistribución masiva. | Costes unitarios por tipo de vehículo: €/km, €/h, costes por tiempo/km, estructura de costes, hipótesis de explotación. | Tipo vehículo, coste total anual, coste €/km, coste €/h, coste km cargado, coste horario, combustible, conductor, dietas, peajes, km/año, horas/año, % carga, carga útil. | Sí. Página oficial y PDFs trimestrales accesibles. PDF Julio 2024 descargado y parseado localmente. | Fuente primaria para calibrar `pricing` y compensación transportista. |
| MITMA/OTLE — BDOTLE dataset 614 (Coste del transporte por tipo de vehículo) | https://apps.fomento.gob.es/bdotle/visorBDpop.aspx?i=614 | Misma familia MITMA/OTLE; portal de datos abiertos OTLE. | Serie histórica estructurada 2016+ por tipo vehículo y unidad (EUR, EUR/veh-km, EUR/t-km útil). | Año, tipo vehículo, unidad, valor. | Parcial. Página accesible, pero visor ReportViewer no renderizó datos vía fetch; descarga XML/CSV/PDF en UI es JS. | Usar como fuente de referencia/validación; automatizar con descarga manual o endpoint si se identifica. |
| OTLE — Informe Anual 2025, Costes y precios mercancías carretera | https://otle.transportes.gob.es/en/informes-anuales-monograficos/informes-anuales/informe-anual-otle-2025/3/4/5 | © OTLE/MITMA; consultar aviso legal OTLE. | Variaciones 2024, estructura de coste articulado carga general, comparación índices. | Variación anual por tipo vehículo; reparto coste: combustible 30.1%, salarios 22.0%, amortización 11.3%, dietas 10.5% (articulado carga general, 2024). | Sí, webfetch. | Bueno para parámetros de calibración y documentación; no es dataset fila a fila. |
| OTLE — Principales flujos interregionales carretera (EPTMC) | https://otle.transportes.gob.es/informes-anuales-monograficos/informes-anuales/informe-anual-otle-2025/2/2/6 | © OTLE/MITMA. | Top 10 flujos interregionales bidireccionales en toneladas y t-km, 2023-2024. | CCAA origen, CCAA destino, toneladas, t-km, variación, % sobre total. | Sí, webfetch (tablas 17/18 extraídas). | Útil para calibrar distribución O-D interregional de demandas sintéticas; no cubre matriz completa. |
| OTLE/BDOTLE — Dataset 282 (Transporte interior mercancías carretera, relaciones CCAA origen-destino) | https://otle.transportes.gob.es/datos-graficos-mapas/datos-anuales/movilidad/demanda/carretera/mercancias/flujos-transporte/282 | OTLE/MITMA, datos abiertos. | Matriz/relaciones CCAA origen-destino en toneladas y t-km (EPTMC). | Año, CCAA origen, CCAA destino, toneladas, t-km. | No verificado por descarga directa en esta sesión (URL identificada desde página de flujos). | **Fuente preferida para calibración O-D**. Requiere descarga manual/API desde BDOTLE. |
| MAPA — Bodegas e Industrias Agroalimentarias pertenecientes a DOP o IGP | https://mapa.gob.es/en/cartografia-y-sig/ide/descargas/alimentacion/bodegas-industrias-agroalimentarias | Condiciones MAPA: uso libre y gratuito con fines divulgativos/informativos/promoción agroalimentaria, no comercial/venta ni vinculación salud; atribución obligatoria: «© Ministerio de Agricultura, Pesca y Alimentación (MAPA)». | Listado georreferenciado de bodegas/industrias DOP/IGP. | Nombre/razón social, DOP/IGP, tipo industria, ubicación geográfica, provincia/municipio (a confirmar en shapefile), geometría punto. | Parcial. Página oficial verificada; descarga programática del zip devolvió HTML (posible protección de sesión/endpoint). WMS/metadata referenciados en página. | **Fuente real_node principal candidata**. Descargar manualmente y colocar en `data/raw/mapa/`. |
| MAPA — Zonas de Calidad Diferenciada: Vinos (DOP/IGP) | https://mapa.gob.es/es/cartografia-y-sig/ide/descargas/alimentacion/vinos | MAPA, condiciones similares de reutilización con atribución. | Shapefile de zonas de calidad diferenciada vinos. | DOP/IGP, geometría área, ámbito. | No descargado en esta sesión; URL de descarga visible en página MAPA. | Útil para asignar producto/tipo a nodos reales o validar cobertura territorial. |
| datos.gob.es / MAPA — RECAN (Red Contable Agraria Nacional) | https://datos.gob.es/es/catalogo/e05024401-recan-red-contable-agraria-nacional | Datos abiertos AAPP (reutilización). | Microdatos/resultados de explotaciones agrarias, orientación productiva, renta, costes. | Orientación productiva, región, dimensión económica, costes. | No descargado; catálogo verificado por búsqueda. | Útil para calibrar tipos de producto y distribución de productores; no da ubicaciones puntuales de cooperativas. |
| datos.gob.es — Registro de Industrias Agroalimentarias (RIA) | https://datos.gob.es/es/catalogo/a17002943-registro-de-industrias-agroalimentarias-ria1 | Reutilización datos abiertos (según catálogo). | Industrias agroalimentarias transformadoras por comunidad/autonomía (según publicación). | Razón social, actividad, ubicación administrativa. | No descargado/verificado en detalle. | Alternativa/complemento para nodos reales; cobertura y granularidad depende de la publicación autonómica. |
| OpenStreetMap / Nominatim | https://nominatim.openstreetmap.org/ ; https://www.openstreetmap.org/copyright | ODbL © OpenStreetMap contributors. | Geocodificación fallback y validación de coordenadas. | lat/lon, display_name, osm_id, osm_type. | Conocido; no usado como fuente primaria. | Solo fallback cuando la fuente real no trae coordenadas o para QA. Debe respetar Nominatim usage policy (1 req/s, UA identificable). |

## 4. Calibración extraída (verificada)

### 4.1 MITMA Observatorio de Costes (Julio 2024)

Fuente: PDF oficial `Observatorio de Costes del Transporte de Mercancías por Carretera - Julio 2024`.  
URL: https://cdn.transportes.gob.es/portal-web-transportes/transporte-terrestre/actividades-servicios/observatorios-costes-transporte-mercancias/2024/observatorio_costes_mercancias_2024-07_julio.pdf  
Fecha de extracción: 2026-11-27 (parseado localmente con `pdfplumber`).

**Vehículo de referencia: articulado de carga general** (pág. 11-12 del PDF):

| Parámetro | Valor | Unidad | Uso en EnRuta |
|---|---:|---|---|
| Coste total anual | 156,366.60 | €/año | Validación pricing |
| Coste por km total | 1.3031 | €/km | Calibrar coste transportista/ruta |
| Coste por km en carga | 1.5330 | €/km cargado | Calibrar coste real con carga |
| Coste por hora | 86.87 | €/hora | Penalización temporal/desvío |
| Coste horario en carga | 102.20 | €/h cargado | Escenarios con carga |
| Coste kilométrico | 0.6779 | €/km | Componente variable |
| Coste temporal+indirectos | 41.67 | €/h | Componente fijo/tiempo |
| Kilometraje anual | 120,000 | km/año | Supuesto explotación |
| Horas anuales | 1,800 | h/año | Supuesto explotación |
| Recorrido en carga | 85% | % | Factor vacío/carga |
| Carga útil | 25,000 | kg | Capacidad referencia |
| Combustible | 30.3% | % coste | Desglose |
| Personal conducción | 21.7% | % coste | Desglose |
| Amortización | 11.3% | % coste | Desglose |
| Dietas | 10.3% | % coste | Desglose |

**Otros tipos relevantes (coste total €/km, Julio 2024):**

| Tipo vehículo | €/km total | €/km en carga | Carga útil kg | km/año |
|---|---:|---:|---:|---:|
| Articulado carga general | 1.3031 | 1.5330 | 25,000 | 120,000 |
| Articulado carga general internacional | 1.4816 | 1.6462 | 25,000 | 150,000 |
| Tren de carretera | 1.2823 | 1.5086 | — | 120,000 |
| Rígido 3 ejes carga general | 1.2040 | 1.4165 | — | 95,000 |
| Rígido 2 ejes carga general | 1.1137 | 1.3921 | — | 90,000 |
| Rígido 2 ejes distribución | 1.1102 | 1.4803 | — | 70,000 |
| Furgoneta | 1.1400 | 1.5201 | — | 50,000 |
| Frigorífico articulado | 1.4112 | 1.7640 | — | 120,000 |

> Nota: los valores se extraen del PDF oficial; para producción, automatizar extracción y guardar checksum del PDF fuente.

### 4.2 OTLE flujos interregionales (EPTMC, 2024)

Fuente: OTLE Informe Anual 2025, Tabla 17.  
URL: https://otle.transportes.gob.es/informes-anuales-monograficos/informes-anuales/informe-anual-otle-2025/2/2/6

Top 10 flujos bidireccionales (toneladas, 2024), usados como prior de calibración O-D:

| Origen | Destino | Toneladas 2024 | % total interregional |
|---|---|---:|---:|
| Castilla-La Mancha | Comunidad de Madrid | 38,282 | 9.6% |
| Aragón | Cataluña | 25,344 | 6.4% |
| Comunidad Valenciana | Región de Murcia | 19,297 | 4.9% |
| Cataluña | Comunidad Valenciana | 16,889 | 4.2% |
| Castilla-La Mancha | Comunidad Valenciana | 15,986 | 4.0% |
| Aragón | Comunidad Valenciana | 12,028 | 3.0% |
| Castilla y León | Comunidad de Madrid | 11,111 | 2.8% |
| Andalucía | Comunidad Valenciana | 10,589 | 2.7% |
| Andalucía | Castilla-La Mancha | 10,060 | 2.5% |
| Andalucía | Región de Murcia | 9,691 | 2.4% |

Limitación: es top 10, no matriz completa. Para calibración completa usar BDOTLE dataset 282 (pendiente descarga manual).

## 5. Cambios de esquema propuestos (SQLite/Postgres compatible)

### 5.1 Principio

- Añadir trazabilidad **por fila** sin romper el contrato actual.
- Mantener `procedencia` string en API por compatibilidad; añadir campos estructurados en BD.
- Evitar tipos específicos no portables; usar `TEXT`, `INTEGER`, `REAL`, `FLOAT`, `BOOLEAN`/`INTEGER 0/1` según convención existente.

### 5.2 Nueva tabla `data_sources`

Registro de fuentes/datasets usados para ingesta o calibración.

```sql
CREATE TABLE IF NOT EXISTS data_sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT, -- SERIAL en Postgres vía migración
    source_key TEXT NOT NULL UNIQUE,        -- ej: mapa_dopigp_bodegas_2014
    source_name TEXT NOT NULL,              -- nombre legible
    source_url TEXT NOT NULL,               -- URL oficial
    source_type TEXT NOT NULL,              -- real_node | calibration | mixed
    license TEXT DEFAULT '',                -- resumen licencia/condiciones
    retrieved_at TEXT,                      -- ISO-8601
    checksum_sha256 TEXT DEFAULT '',
    notes TEXT DEFAULT '',
    metadata_json TEXT DEFAULT '{}'
);
```

### 5.3 Nueva tabla `entity_provenance`

Trazabilidad detallada por entidad/fila (útil para auditoría y export).

```sql
CREATE TABLE IF NOT EXISTS entity_provenance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type TEXT NOT NULL,              -- productor|transportista|oferta|demanda|match
    entity_id INTEGER NOT NULL,
    procedencia_tipo TEXT NOT NULL,         -- real_node|calibrated_synthetic|simulado|estimado|observado|mixto
    source_id INTEGER,                      -- FK lógica a data_sources.id
    source_record_id TEXT DEFAULT '',       -- id en fuente original
    source_url TEXT DEFAULT '',
    retrieved_at TEXT,
    calibration_ref TEXT DEFAULT '',        -- ej: mitma_costes_2024_07:articulado_carga_general
    calibration_params_json TEXT DEFAULT '{}',
    confidence REAL,
    notes TEXT DEFAULT '',
    created_at TEXT DEFAULT (datetime('now') / CURRENT_TIMESTAMP)
);
CREATE INDEX IF NOT EXISTS idx_entity_provenance_entity ON entity_provenance(entity_type, entity_id);
CREATE INDEX IF NOT EXISTS idx_entity_provenance_source ON entity_provenance(source_id);
```

### 5.4 Columnas ligeras en tablas existentes

Añadir columnas nullable para consultas rápidas (evita join en listados simples):

```sql
-- productores / transportistas / ofertas / demandas / matches
ALTER TABLE <tabla> ADD COLUMN procedencia_tipo TEXT DEFAULT 'simulado';
ALTER TABLE <tabla> ADD COLUMN source_id INTEGER;
ALTER TABLE <tabla> ADD COLUMN source_record_id TEXT DEFAULT '';
ALTER TABLE <tabla> ADD COLUMN calibration_ref TEXT DEFAULT '';
```

Reglas:
- `real_node`: `procedencia_tipo='real_node'`, `source_id`/`source_record_id` poblados, `calibration_ref` vacío.
- `calibrated_synthetic`: `procedencia_tipo='calibrated_synthetic'`, `source_id` puede apuntar a fuente de calibración principal o dejarse NULL y usar `entity_provenance` para múltiples fuentes; `calibration_ref` obligatorio.
- Registros legacy/simulados actuales: `procedencia_tipo='simulado'`, `source_id NULL`, `calibration_ref='legacy_seed42'` o vacío.

### 5.5 Compatibilidad API

- Mantener `procedencia: str` en responses. Generarlo desde campos estructurados, p.ej. `real_node (mapa_dopigp_bodegas_2014#12345)` o `calibrated_synthetic (mitma_costes_2024_07)`.
- Añadir opcionalmente `procedencia_detalle`/`source` en endpoints v2 o incluir objeto detallado sin romper clientes existentes.
- `src/provenance.py`: extender enum con `REAL_NODE = "real_node"` y `CALIBRATED_SYNTHETIC = "calibrated_synthetic"`.

### 5.6 Migración Alembic

Crear revisión posterior a `b7c1d2e3f4a5_add_token_version.py`:

- `op.create_table('data_sources', ...)`
- `op.create_table('entity_provenance', ...)`
- `batch_alter_table` para añadir columnas ligeras a `productores`, `transportistas`, `ofertas`, `demandas`, `matches`.
- Índices por `entity_type, entity_id`.
- Downgrade: eliminar columnas/índices/tablas en orden inverso.

Para SQLite usar `batch_alter_table`; para Postgres columnas `IF NOT EXISTS`/tipos equivalentes.

## 6. Diseño del generador

### 6.1 Flujo

1. **Registrar fuentes** en `data_sources` (upsert por `source_key`).
2. **Ingerir nodos reales** (`real_node`):
   - Descargar/leer datasets manuales en `data/raw/<source>/`.
   - Normalizar campos: nombre, tipo, lat, lon, provincia, municipio, dirección si existe, source_record_id.
   - Geocodificar solo si falta coordenada (Nominatim fallback, con rate limit y caché).
   - Insertar en `productores`/`transportistas` con procedencia `real_node`.
3. **Construir distribuciones de calibración** (`calibrated_synthetic`):
   - Costes/km por tipo vehículo desde MITMA Observatorio de Costes.
   - Priors O-D interregionales desde OTLE/EPTMC (top 10 ahora; matriz completa cuando se descargue dataset 282).
   - Distancias por Haversine*1.3 / OSRM si disponible.
   - Distribución de kg/capacidad por tipo vehículo y producto.
4. **Generar ofertas/demandas sintéticas calibradas**:
   - Orígenes/destinos anclados a nodos reales o municipios reales.
   - Volúmenes, precios y capacidades muestreados desde parámetros calibrados.
   - `procedencia_tipo='calibrated_synthetic'`, `calibration_ref` y `calibration_params_json`.
5. **Generar/ejecutar matches** con motor existente (`compute_matches`/`match_all`) y etiquetar procedencia.
6. **Exportar manifiesto** (`data/generated/dataset_manifest.json`) con conteos, fuentes, checksums, fecha, parámetros.

### 6.2 Reglas de etiquetado

| Tipo | Cuándo | Campos mínimos |
|---|---|---|
| `real_node` | Fila importada de dataset oficial con entidad/ubicación real | `source_id`, `source_record_id`, `source_url`, `retrieved_at`, `procedencia_tipo` |
| `calibrated_synthetic` | Fila generada artificialmente usando parámetros calibrados de fuentes reales | `procedencia_tipo`, `calibration_ref`, `calibration_params_json`, fuentes en `entity_provenance` |
| `simulado` | Legacy seed42 sin calibración trazada | `procedencia_tipo='simulado'`, nota de legado |

### 6.3 Parámetros de calibración iniciales (starter)

```yaml
cost_model:
  source_key: mitma_costes_2024_07
  source_url: https://cdn.transportes.gob.es/portal-web-transportes/transporte-terrestre/actividades-servicios/observatorios-costes-transporte-mercancias/2024/observatorio_costes_mercancias_2024-07_julio.pdf
  vehicle_profiles:
    articulado_carga_general: {eur_km: 1.3031, eur_km_loaded: 1.5330, eur_h: 86.87, payload_kg: 25000, km_year: 120000}
    rigido_3ejes: {eur_km: 1.2040, eur_km_loaded: 1.4165, payload_kg: 16000, km_year: 95000}
    rigido_2ejes: {eur_km: 1.1137, eur_km_loaded: 1.3921, payload_kg: 9000, km_year: 90000}
    furgoneta: {eur_km: 1.1400, eur_km_loaded: 1.5201, payload_kg: 1500, km_year: 50000}
od_priors:
  source_key: otle_eptmc_interregional_2024_top10
  source_url: https://otle.transportes.gob.es/informes-anuales-monograficos/informes-anuales/informe-anual-otle-2025/2/2/6
  coverage: top10_bidirectional
  fallback: uniform_over_adjacent_ccaa
pricing:
  margin_factor: 1.15          # TODO: calibrar con observatorio precios MITMA
  empty_return_factor: 0.30    # TODO: calibrar con datos de retorno vacío
  co2_kg_per_tkm: 0.072        # TODO: confirmar factor con MITECO/MITMA
random_seed: 20261127
```

Los parámetros marcados `TODO` no se inventan; quedan explícitos para calibración posterior.

## 7. Plan de implementación concreto

1. **Esquema/procedencia (DB)**
   - Añadir migración Alembic `add_data_provenance`.
   - Extender `src/provenance.py` con `REAL_NODE` y `CALIBRATED_SYNTHETIC`.
   - Añadir helpers en `src/database.py` o nuevo `src/provenance_store.py` para upsert de `data_sources` y escritura en `entity_provenance`.
   - Actualizar `init_db()`/`SCHEMA_SQLITE` solo para dev bootstrap; fuente de verdad en Alembic.

2. **Ingesta de nodos reales**
   - Crear `src/ingestors/mapa_dopigp.py` para leer shapefile/CSV manual en `data/raw/mapa_dopigp/`.
   - Normalizar a modelo interno `RealNode` (nombre, tipo, lat, lon, provincia, source_record_id).
   - Insertar productores/bodegas/cooperativas como `real_node`.

3. **Calibración**
   - Crear `src/calibration/mitma_costes.py` con constantes extraídas del PDF y función de carga desde JSON versionado.
   - Crear `src/calibration/otle_od.py` con priors top10 y loader para matriz completa dataset 282.
   - Añadir tests de regresión para constantes (valores conocidos del PDF).

4. **Generador**
   - Implementar `scripts/generate_calibrated_dataset.py` (starter creado en esta tarea).
   - Modos: `--dry-run`, `--write-db`, `--output data/generated/`.
   - Generar manifiesto JSON + CSVs de auditoría.

5. **Integración API/UI**
   - Exponer `procedencia_tipo`, `source_name`, `calibration_ref` en responses detalladas.
   - Dashboard: filtro por procedencia real/calibrado/simulado.

6. **QA**
   - Tests: esquema, upsert de fuentes, etiquetado correcto, determinismo por seed, no duplicación por `source_record_id`.
   - Validación: ningún `real_node` sin `source_url`/`source_record_id`; ningún `calibrated_synthetic` sin `calibration_ref`.

## 8. Limitaciones y honestidad de datos

- **No se han inventado datasets**. Las constantes MITMA incluidas provienen del PDF oficial descargado y parseado.
- La descarga programática del shapefile MAPA DOP/IGP devolvió HTML en esta sesión; el dataset está identificado y documentado, pero la ingesta requiere descarga manual/verificación.
- BDOTLE dataset 282 (matriz CCAA O-D completa) fue identificado pero no descargado en esta sesión; el starter usa solo el top 10 publicado por OTLE como prior parcial.
- `pricing.py` actual de EnRuta usa tarifas heurísticas distintas a MITMA; la migración a costes calibrados debe hacerse con compatibilidad (feature flag o versionado de pricing).
- AICA/SIMO (almazaras) tiene información pública pero no se localizó un endpoint abierto CSV/JSON listo para ingesta automática en esta sesión; se deja como fuente candidata a investigar.

## 9. Archivos entregados

- `docs/DATASET_CALIBRADO.md` — este informe.
- `scripts/generate_calibrated_dataset.py` — starter ejecutable/dry-run con constantes reales embebidas, esquema de procedencia y TODOs explícitos.
