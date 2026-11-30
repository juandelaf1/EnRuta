# Contrato de integración EnRuta — Capability L1 (logística)

> Estado: **implementado en EnRuta (MVP técnico)**. Ver `docs/INTEGRACION_POOLAR_L1.md` para la guía de integración completa (auth, correlation, ejemplos, checklist). No afirmar integración productiva con Poolar sin validación end-to-end en el repo Poolar.

## 1. Frontera y responsabilidad

- **EnRuta** (autónomo): ofertas, demandas, matching, rutas estimadas, costes/CO₂ estimados, procedencia, operación logística.
- **POOLAR** (orquestador): coordinación multi-capacidad, gobierno de iniciativas, composición de módulos. 
- **Regla**: POOLAR se adapta al contrato de EnRuta; EnRuta no depende en runtime de POOLAR.

## 2. Capability actual

| Campo | Valor |
|---|---|
| Capability | `logistics.evaluate_stateless` (L1) |
| Endpoint | `POST /matches/evaluate` |
| `contract_version` | `logistics-l1/0.1` |
| Auth | JWT usuario o M2M key con scope `logistics:evaluate` (`ENRUTA_M2M_KEYS`) |
| Idempotencia | `/matches/evaluate` es stateless (idempotente por mismo input/config). `/matches/run` soporta `idempotency_key` + `scope`. |
| Correlation | `X-Correlation-Id`/`X-Request-Id` aceptado y ecoado en respuesta; incluido en logs/audit. |

## 3. Request (resumen)

```json
{
  "ofertas": [{"id":1,"origen_lat":...,"origen_lon":...,"destino_lat":...,"destino_lon":...,"capacidad_disponible_kg":...}],
  "demandas": [{"id":1,"origen_lat":...,"origen_lon":...,"destino_lat":...,"destino_lon":...,"kg":...,"urgente":0}],
  "max_detour_pct": 20,
  "max_detour_km": 50,
  "top_k": 500,
  "include_weather": false
}
```

Límites actuales: `ofertas<=500`, `demandas<=500`, `top_k<=2000`.

## 4. Response (resumen)

```json
{
  "contract_version": "logistics-l1/0.1",
  "count": 1,
  "procedencia": "estimado; actores/datos pueden ser simulados segun origen",
  "matches": [{
    "oferta_id": 1, "demanda_id": 2, "score": 0.82,
    "extra_km": 12.3, "detour_pct": 8.1, "ruta_original_km": 120.0,
    "ahorro_co2_kg": 4.2, "capacidad_usada_pct": 60.0,
    "coste_enruta_eur": 10.0, "coste_tradicional_eur": 15.0, "ahorro_eur": 5.0,
    "procedencia": "estimado (haversine*1.3, motor simulacion-sobre-base-real)",
    "procedencia_detalle": {"ruta":"estimado:haversine*1.3","co2":"estimado:heuristica_factor_emision","coste":"estimado:pricing_heuristico","matching":"estimado:reglas_desvio_capacidad_urgencia"}
  }]
}
```

## 5. Errores y degradación

| Caso | Comportamiento |
|---|---|
| Auth inválida/scope faltante | 401/403 |
| Validación | 422 |
| Rate limit | 429 |
| Weather provider falla con `include_weather=true` | Degrada por match: `weather_procedencia="no_disponible:*"`, no bloquea evaluación |
| Batch vacío | 200, `count=0`, `matches=[]` |

## 6. Semántica y limitaciones

- **Estimaciones**: rutas Haversine*1.3, coste/pricing heurístico, CO₂ heurístico, matching por reglas. No son precios/contratos reales.
- **Procedencia**: puede ser simulada/calibrada según origen de datos; consumidor debe mostrarlo.
- **Sin persistencia**: evaluate no escribe BD; para operación persistida usar APIs de ofertas/demandas/matches de EnRuta.

## 7. Compatibilidad y versionado

- Cambios compatibles: campos opcionales adicionales, nuevos valores de procedencia documentados.
- Cambios incompatibles: renombrar/eliminar campos, cambiar semántica, cambiar auth. Requieren nueva `contract_version`.
- Mantener `logistics-l1/0.1` estable hasta decisión aprobada.

## 8. Pruebas de contrato existentes

- `tests/test_contract_health.py`
- `tests/test_evaluate_contract.py`
- `tests/test_m2m.py`

## 9. Pendientes para integración POOLAR validada

- [x] Correlation ID explícito (`X-Correlation-Id` ecoado).
- [x] Idempotencia: evaluate stateless; `/matches/run` con `idempotency_key`.
- [x] Guía integración y ejemplos: `docs/INTEGRACION_POOLAR_L1.md`.
- [ ] Catálogo formal de errores/warnings (ampliar más allá de 401/403/422/429/5xx/degradación).
- [ ] Prueba consumidor externo (mock Poolar) en CI.
- [ ] Rotación M2M/secret manager en entorno real.
- [ ] SLA/latencia/cotas por entorno (definir tras baseline).
- [ ] Evidencia de integración E2E real en repo Poolar (no afirmar sin ejecutar).
