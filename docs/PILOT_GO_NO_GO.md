# Piloto real y Go/No-Go - EnRuta

## Objetivo
Validar EnRuta en operación real con actores, datos y flujo económico reales antes de escalar.

## Alcance mínimo del piloto
- **Zona**: 1 provincia/comarca (definir).
- **Duración**: 4-8 semanas.
- **Actores**: transportistas reales, productores/establecimientos reales, 1 operador/admin.
- **Volumen objetivo**: N ofertas activas, N demandas reales, N matches aceptados.

## Requisitos de datos reales
- [ ] Actores verificados (identidad, contacto, rol, zona).
- [ ] Ofertas con origen/destino/fecha/capacidad real.
- [ ] Demandas con producto/kg/ventana/urgencia real.
- [ ] Registro de resultado: aceptado, completado, cancelado, motivo.
- [ ] Evidencia de coste/ahorro observado vs estimado (aunque sea manual).

## Flujo operativo
- [ ] Alta y onboarding de actores.
- [ ] Creación de oferta/demanda.
- [ ] Generación de matches (worker/cron) y notificación.
- [ ] Aceptación/rechazo con responsable identificado.
- [ ] Cierre operativo: recogida/entrega/incidencia.
- [ ] Registro de pago/liquidación (quién paga, cuándo, prueba).

## Responsabilidad y cumplimiento
- [ ] Condiciones de servicio y responsabilidad por transporte.
- [ ] Consentimiento y tratamiento de datos personales.
- [ ] Trazabilidad/auditoría de acciones críticas.
- [ ] Plan de incidencias (clima, cancelación, daño, retraso).

## Criterios Go/No-Go
**Go** si:
- Tasa de matches aceptados >= umbral definido.
- Al menos X operaciones completadas sin incidencias graves.
- Error de estimación coste/tiempo dentro de tolerancia acordada.
- Sin fallos críticos de seguridad/datos.

**No-Go** si:
- Datos insuficientes o baja participación real.
- Incidencias graves de seguridad/responsabilidad.
- Desviación grande entre estimado y observado sin explicación.
- Operación manual no sostenible.

## Evidencias a capturar
- Métricas: matches creados/aceptados/completados, tiempos, coste estimado vs real, CO2 estimado.
- Logs/auditoría de eventos críticos.
- Feedback cualitativo de actores.
- Lista de bugs/bloqueos y decisiones.

## Actualizaci?n Fase 5 (2026-11-27, auditor?a local)

| Criterio | Estado | Nota |
|---|---|---|
| Seguridad auth/autorizaci?n | NO-GO/PARCIAL | JWT funcional; localStorage XSS risk; visibilidad p?blica ofertas/demandas por dise?o actual/tests |
| Aislamiento datos | PARCIAL | Matches scoping OK; ofertas/demandas p?blicas por contrato actual |
| Procedencia datos | NO-GO | Mayor?a demo/sint?tico; procedencia estructurada no migrada |
| Backups/restore | BLOQUEADO EXTERNO | Postgres gestionado/backups no validados en prod |
| Workers/jobs resiliencia | PARCIAL | Async/idempotente/stale handling; falta concurrencia/lease pruebas |
| Infra prod (dominio/TLS/secrets) | BLOQUEADO EXTERNO | No provisionado |
| Piloto actores/datos reales | NO-GO | Sin actores/operaciones reales verificadas |
| E2E/a11y/QA | PARCIAL | Vitest/build OK; Playwright autenticado pendiente |

**Decisi?n**: NO-GO para producci?n/piloto real. GO solo para staging/demo controlada con etiquetado demo/estimado.
