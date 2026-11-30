# Integración Poolar L1 — EnRuta Logistics Engine

> Estado: **implementado en EnRuta (este repo)**. Este documento define cómo Poolar (u otro orquestador) consume EnRuta como motor logístico L1 sin duplicar lógica de matching/ruta/coste.

## 1. Principios

- **EnRuta es el motor logístico**: matching, desvío, coste/CO2 estimado, evidencia climática opcional.
- **Poolar es el orquestador**: identidad/producto, UX, pago, disputa, políticas de negocio.
- **Sin duplicación**: Poolar no reimplementa scoring/coste/ruta; consume el contrato.
- **Proveniencia explícita**: toda salida relevante indica procedencia (`observado`, `estimado`, `externo:*`, `no_disponible:*`).
- **Degradación controlada**: fallos de dependencias opcionales (clima) no bloquean el cálculo base.

## 2. Contrato y descubrimiento

- **OpenAPI**: `GET /openapi.json` (si docs habilitados) o `docs/openapi.json` en repo.
- **Health/capabilities**: `GET /health`
  - `contract_version`: `"logistics-l1/0.1"`
  - `capabilities.matches_evaluate_stateless`: `true`
  - `capabilities.evaluate_cost_breakdown`: `true`
  - `capabilities.evaluate_weather_optional`: `true`
  - `capabilities.m2m_scopes`: `["logistics:evaluate"]`
  - `data_provenance`: procedencia operativa declarada.
- **Ready**: `GET /ready` (DB conectada).

## 3. Autenticación

### Usuario (JWT)
- `POST /auth/login` → `access_token`.
- Header: `Authorization: Bearer <token>`.

### M2M (servicio a servicio, recomendado para Poolar)
- Config EnRuta: `ENRUTA_M2M_KEYS=poolar:<secret>:logistics:evaluate`
- Header: `X-API-Key: <secret>` (o `Authorization: Bearer <secret>`).
- Scope requerido: `logistics:evaluate` para `POST /matches/evaluate`.
- Rate limit: `ENRUTA_M2M_RATE_LIMIT` (default `120/minute`).

## 4. Correlación y auditoría

- Enviar `X-Correlation-Id` (o `X-Request-Id`) en cada request.
- EnRuta lo ecoa en la respuesta (`X-Correlation-Id`) y lo incluye en logs/audit.
- Recomendación Poolar: usar un ID de traza por operación de negocio y propagarlo a EnRuta.

## 5. Endpoint L1 principal: `POST /matches/evaluate`

Evaluación **stateless**: no persiste matches ni modifica BD.

### Request (ejemplo)
```json
{
  "max_detour_pct": 15,
  "max_detour_km": 30,
  "top_k": 50,
  "include_weather": false,
  "ofertas": [
    {
      "id": 101,
      "origen_lat": 40.4168, "origen_lon": -3.7038,
      "destino_lat": 41.3874, "destino_lon": 2.1686,
      "capacidad_disponible_kg": 1200,
      "transportista": "T-101"
    }
  ],
  "demandas": [
    {
      "id": 501,
      "origen_lat": 40.6, "origen_lon": -3.5,
      "destino_lat": 41.1, "destino_lon": 1.9,
      "kg": 300,
      "producto": "naranjas",
      "productor": "P-501",
      "urgente": 0
    }
  ]
}
```

### Response (campos clave)
```json
{
  "contract_version": "logistics-l1/0.1",
  "count": 1,
  "procedencia": "estimado; actores/datos pueden ser simulados segun origen",
  "matches": [
    {
      "oferta_id": 101,
      "demanda_id": 501,
      "score": 82.3,
      "extra_km": 12.4,
      "detour_pct": 4.1,
      "ruta_original_km": 505.0,
      "ahorro_co2_kg": 3.4,
      "capacidad_usada_pct": 25.0,
      "coste_enruta_eur": 91.1,
      "coste_tradicional_eur": 133.9,
      "ahorro_eur": 42.8,
      "ahorro_pct": 31.96,
      "ingreso_transportista_eur": 7.44,
      "procedencia": "estimado (haversine*1.3, pricing_heuristico)",
      "procedencia_detalle": {
        "ruta": "estimado:haversine*1.3",
        "co2": "estimado:heuristica_factor_emision",
        "coste": "estimado:pricing_heuristico",
        "matching": "estimado:reglas_desvio_capacidad_urgencia"
      }
    }
  ]
}
```

### Clima opcional (`include_weather=true`)
- Añade por match: `weather_hazard`, `recomendacion_clima`, `weather_penalty_pct`, `weather_summary`, `weather_fuente`, `weather_procedencia`.
- `procedencia_detalle.clima` = `externo:<fuente>; agregacion estimada` o `no_disponible:*`.
- **Degradación por match**: si el proveedor falla, el match se devuelve igual con `weather_procedencia="no_disponible:<ErrorType>"`; la evaluación no falla completa.

## 6. Idempotencia y modos

- `/matches/evaluate` es **stateless**: idempotente por naturaleza para el mismo input (salvo cambios de factores/config externos).
- `/matches/run` (persistido, autónomo) soporta `idempotency_key` y `scope`; reutiliza run fresco del mismo owner/clave.
- Para L1 Poolar, preferir `/matches/evaluate`; usar `/matches/run` solo en modo autónomo EnRuta.

## 7. Errores y manejo

| Caso | Comportamiento | Acción Poolar |
|---|---|---|
| 401/403 | Auth/scope inválido | Revisar key/scope/JWT |
| 422 | Validación input | Corregir payload (límites, rangos lat/lon/kg) |
| 429 | Rate limit | Backoff/retry con jitter |
| 5xx | Error interno | Retry acotado; no asumir persistencia |
| Weather provider down (`include_weather=true`) | 200 con `weather_procedencia=no_disponible:*` | Mostrar resultado base; marcar clima no disponible |

## 8. Límites actuales (validación)

- `ofertas`, `demandas`: max 500 elementos por request.
- `max_detour_pct`: 0–100.
- `max_detour_km`: 0–500.
- `top_k`: 1–2000.
- Coordenadas: lat -90..90, lon -180..180.
- `kg/capacidad_disponible_kg`: >0.

## 9. Checklist de integración Poolar

- [ ] Configurar `ENRUTA_M2M_KEYS` con scope `logistics:evaluate`.
- [ ] Llamar `/health` al arrancar y cachear `contract_version/capabilities`.
- [ ] Enviar `X-Correlation-Id` en todas las llamadas.
- [ ] Usar `/matches/evaluate` para decisión logística; no duplicar scoring.
- [ ] Tratar costes/CO2/ruta como **estimados** salvo procedencia observada.
- [ ] Manejar degradación clima (`no_disponible:*`).
- [ ] Registrar respuesta/`contract_version` para auditoría.
- [ ] No exponer secretos M2M en frontend.