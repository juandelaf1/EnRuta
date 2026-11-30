# Privacidad, Minimización y Retención — EnRuta (MVP)

> Borrador operativo para Escenario A. Validar con legal/DPO antes de piloto/producción real.

## Principios

- **Minimización**: recoger solo datos necesarios para matching/logística.
- **Procedencia**: marcar origen de datos (`observado/estimado/sintetico/simulado`).
- **Opt-in ubicación en tiempo real**: nunca por defecto; consentimiento explícito, finalidad clara, revocable.
- **Retención limitada**: definir TTL por categoría; borrar/anonimizar al vencer.

## Categorías de datos

| Categoría | Ejemplos | Base/nota | Retención sugerida (MVP) |
|---|---|---|---|
| Cuenta | email, nombre, tipo, password hash | Necesario para servicio | Mientras cuenta activa; borrar/anonimizar tras cierre + plazo legal |
| Operación logística | ofertas, demandas, matches, estado | Necesario para servicio | 24 meses operativo; luego anonimizar agregados |
| Ubicación puntual | coords origen/destino en oferta/demanda | Necesario para matching | Mientras entidad activa + plazo operativo |
| Ubicación tiempo real | trazas GPS/device | **Opt-in** | 7-30 días por defecto; configurable; minimizar precisión |
| Evidencia climática | reportes usuario, respuestas proveedor | Operación/seguridad | 12 meses; agregados sin PII |
| Auditoría/logs | correlation_id, actor, acción | Seguridad/compliance | 90-180 días logs; auditoría según requisito |

## Controles MVP

- No exponer PII innecesaria en endpoints públicos (`/ofertas/public`, `/demandas/public` ya limitan campos).
- Coordenadas exactas: solo a participantes/autorizados cuando aplique; evaluar redondeo/fuzzing en público.
- `X-Correlation-Id`: no incluir PII; usar UUID opaco.
- `/metrics`: proteger en edge o token interno; no exponer público.
- Secretos: secret manager, rotación, nunca en frontend/logs.
- Backups: cifrados en reposo/transporte, acceso restringido, mismo TTL/retención.

## Pendientes antes de piloto real

- [ ] Revisión legal/DPO y base jurídica.
- [ ] Política de consentimiento y UI para ubicación tiempo real.
- [ ] DPIA/TRA si se procesa ubicación en tiempo real a escala.
- [ ] Procedimiento DSAR (acceso/borrado/portabilidad).
- [ ] Anonimización/pseudonimización en exports analíticos.