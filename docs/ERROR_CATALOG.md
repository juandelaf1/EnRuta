# Catálogo de Errores — EnRuta API

> Shape estable (backward-compatible): toda respuesta de error incluye `detail` (legacy) y `error{code,message,correlation_id,detail?}`.

## Shape

```json
{
  "detail": "Mensaje o estructura legacy",
  "error": {
    "code": "validation_error",
    "message": "Request validation failed",
    "correlation_id": "uuid",
    "detail": [...]
  }
}
```

## Códigos

| HTTP | code | Retryable | Descripción | Acción cliente |
|---:|---|---:|---|---|
| 400 | `http_400`/específico | No | Request inválida/regla negocio | Corregir input |
| 401 | `http_401` | No | Auth ausente/inválida | Login/refresh token |
| 403 | `forbidden`/`insufficient_scope`/`match_run_disabled`/`admin_required` | No | Sin permisos/scope/feature | Revisar rol/scope/config |
| 404 | `http_404` | No | Recurso no encontrado | Verificar ID |
| 422 | `validation_error` | No | Validación schema/campo | Corregir payload |
| 429 | `rate_limit_exceeded` | Sí (backoff) | Rate limit | Backoff con jitter |
| 500 | `internal_error` | Sí (cauto) | Error no controlado | Retry acotado, reportar correlation_id |
| 502 | `geocode_failed:*` | Sí | Dependencia geocode | Retry/fallback |
| 503 | `analytics_export_unavailable:*`/ready DB unavailable | Sí | Dependencia no disponible | Retry/alerta ops |

## Degradaciones (no error HTTP)

| Caso | Señal | Comportamiento |
|---|---|---|
| Weather provider falla en evaluate | `weather_procedencia="no_disponible:*"` | 200, match base devuelto |
| Fuente geo opcional | `procedencia` indica fallback | 200 con procedencia explícita |

## Contrato

- Clientes deben tolerar campos nuevos en `error`.
- `detail` se mantiene por compatibilidad; nuevos integradores deben usar `error.code`.
- `correlation_id` debe registrarse en soporte/incidencias.