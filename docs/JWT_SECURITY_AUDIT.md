# Auditoría de seguridad JWT — EnRuta (Fase 3)

> Estado: auditoría documental. No se cambió el backend auth en esta fase.

## 1. Arquitectura actual observada

- **Backend**: FastAPI + JWT (access/refresh según implementación en `src/api/auth.py` y rutas auth). Revocación por `token_version`; logout/refresh presentes. Tests P0 existen.
- **Frontend**: `frontend/src/features/auth/AuthContext.tsx` guarda token en `localStorage` (`enruta_token`), lo carga al iniciar, llama `/auth/me`, y en 401 limpia estado (ver `frontend/src/lib/api.ts` interceptor).
- **Transporte**: Authorization Bearer header desde cliente JS.

## 2. Riesgos

| Riesgo | Severidad | Observación |
|---|---|---|
| XSS → robo de token | Alta | `localStorage` es legible por JS; cualquier XSS puede exfiltrar token. |
| Falta de CSRF en cookies | N/A ahora | No se usan cookies auth; si se migra, requiere CSRF/SameSite. |
| Refresh token lifecycle | Media | Verificar rotación, revocación, reuse detection, TTLs. |
| 401/403 UX | Media | Interceptor limpia token; falta manejo fino de sesión expirada con mensaje claro en todas las vistas. |
| Logging sensible | Media | Asegurar que tokens/passwords no se registran en frontend/backend logs. |
| Almacenamiento multi-tab | Baja | localStorage compartido; logout debe propagarse. |

## 3. Alternativas

1. **Mantener Bearer + localStorage (actual)**: simple; requiere defensa XSS fuerte (CSP, sanitización, dependencias, revisión). Riesgo residual alto ante XSS.
2. **Cookies HttpOnly + Secure + SameSite=Lax/Strict**: recomendable para web. Requiere CSRF protection (double-submit o SameSite+origin checks), cambios CORS/credentials, y soporte en FastAPI.
3. **BFF (Backend-for-Frontend)**: mejor aislamiento para SPA; más complejidad operativa.

## 4. Recomendación

- Corto plazo: endurecer XSS (CSP estricta, revisión deps, no `dangerouslySetInnerHTML`, sanitizar inputs renderizados), asegurar no-log de secretos, mejorar UX 401/expiración.
- Medio plazo: migrar a **cookies HttpOnly Secure SameSite** con CSRF si el despliegue lo permite; mantener compatibilidad móvil/API.
- No cambiar backend a ciegas en esta fase.

## 5. Cambios necesarios para migración cookies (propuesta)

- Backend: set-cookie access/refresh, endpoint refresh por cookie, CSRF token/origin validation, CORS `allow_credentials` acotado.
- Frontend: `withCredentials`, eliminar localStorage token, manejar 401 con refresh silencioso.
- Tests: auth P0, CSRF, logout, refresh rotation, XSS smoke.