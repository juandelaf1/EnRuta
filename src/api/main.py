import logging
import os
import uuid
from contextlib import asynccontextmanager
from datetime import UTC

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.api.models import ProvinciaResponse
from src.api.routes import auth, demandas, matches, ofertas, weather
from src.config import configure_logging, correlation_id_ctx
from src.database import get_connection, init_db

configure_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    # Marcar jobs de matching hu?rfanos tras restart (best-effort)
    try:
        from datetime import datetime

        from src.database import get_connection

        with get_connection() as conn:
            conn.execute(
                "UPDATE match_runs SET status = 'failed', error = COALESCE(error, 'interrupted_by_restart'), finished_at = ? WHERE status IN ('queued','running')",
                (datetime.now(UTC).isoformat(),),
            )
    except Exception:
        logging.getLogger(__name__).warning("No se pudo limpiar match_runs hu?rfanos al arrancar", exc_info=True)
    secret = os.getenv("ENRUTA_SECRET_KEY", "")
    env = os.getenv("ENRUTA_ENV", "").lower()
    if secret in ("", "enruta-secret-change-in-production") and env != "test":
        msg = "ENRUTA_SECRET_KEY usa valor por defecto/dev o no est? configurada; configurar secreto fuerte fuera de test."
        if env == "production":
            raise RuntimeError(msg)
        logging.getLogger(__name__).warning(msg)
    cors_origins = [o.strip() for o in os.getenv("ENRUTA_CORS_ORIGINS", "*").split(",") if o.strip()]
    if env == "production" and any(o == "*" for o in cors_origins):
        raise RuntimeError("ENRUTA_CORS_ORIGINS no puede ser '*' en producci?n.")
    yield



_env = os.getenv("ENRUTA_ENV", "").lower()
_enable_docs_env = os.getenv("ENRUTA_ENABLE_DOCS", "").strip().lower()
if _enable_docs_env in {"1", "true", "yes", "on"}:
    _enable_docs = True
elif _enable_docs_env in {"0", "false", "no", "off"}:
    _enable_docs = False
else:
    _enable_docs = _env != "production"

app = FastAPI(
    title="EnRuta API",
    description="Log?stica colaborativa rural + inteligencia clim?tica",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs" if _enable_docs else None,
    redoc_url="/redoc" if _enable_docs else None,
    openapi_url="/openapi.json" if _enable_docs else None,
)

# Observabilidad opcional (no hard-deps)
_sentry_dsn = os.getenv("SENTRY_DSN", "").strip()
if _sentry_dsn:
    try:
        import sentry_sdk

        sentry_sdk.init(
            dsn=_sentry_dsn,
            environment=os.getenv("ENRUTA_ENV", "development"),
            traces_sample_rate=float(os.getenv("SENTRY_TRACES_SAMPLE_RATE", "0.0")),
        )
    except Exception:
        logging.getLogger(__name__).warning("SENTRY_DSN set but sentry-sdk not available/failed to init")

if os.getenv("ENRUTA_METRICS_ENABLED", "").lower() in {"1", "true", "yes", "on"}:
    try:
        from prometheus_fastapi_instrumentator import Instrumentator

        Instrumentator().instrument(app).expose(app, endpoint="/metrics", include_in_schema=False)
    except Exception:
        logging.getLogger(__name__).warning("ENRUTA_METRICS_ENABLED set but prometheus instrumentation unavailable")

_cors_origins = [o.strip() for o in os.getenv("ENRUTA_CORS_ORIGINS", "*").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=False,  # Bearer/API key auth; no cookies
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def correlation_id_middleware(request: Request, call_next):
    cid = request.headers.get("X-Correlation-Id") or request.headers.get("X-Request-Id") or str(uuid.uuid4())
    request.state.correlation_id = cid
    token = correlation_id_ctx.set(cid)
    try:
        response = await call_next(request)
    finally:
        correlation_id_ctx.reset(token)
    response.headers["X-Correlation-Id"] = cid
    # Security headers (básicos; HSTS solo si se fuerza vía edge/TLS)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    if os.getenv("ENRUTA_HSTS", "").lower() == "true":
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response

app.include_router(auth.router)
app.include_router(ofertas.router)
app.include_router(demandas.router)
app.include_router(matches.router)
app.include_router(weather.router)



@app.get("/", include_in_schema=False)
def root():
    return {
        "service": "enruta-api",
        "status": "ok",
        "docs": "/docs" if _enable_docs else None,
        "health": "/health",
        "ready": "/ready",
    }


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return Response(status_code=204)


@app.get("/v1/models", include_in_schema=False)
def openai_models_stub():
    return JSONResponse(
        status_code=404,
        content={
            "detail": "EnRuta no implementa la API compatible con OpenAI (/v1/models). Usa /docs para ver los endpoints disponibles.",
        },
    )


@app.get("/health")
def health():
    return {
        "status": "ok",
        "version": "0.1.0",
        "service": "enruta-api",
        "contract_version": "logistics-l1/0.1",
        "capabilities": {
            "matches_evaluate_stateless": True,
            "matches_run_persisted": True,
            "evaluate_cost_breakdown": True,
            "evaluate_weather_optional": True,
            "weather_route_via_skycast": True,
            "openapi": "/openapi.json" if _enable_docs else None,
            "ready": "/ready",
            "m2m_scopes": ["logistics:evaluate"],
        },
        "data_provenance": {
            "actores": "sintetico/simulado (seed 42)",
            "base_municipal": "real/curada (INE 2024 + coords)",
            "matching": "estimado (haversine*1.3, reglas desvio/capacidad/urgencia)",
            "coste_co2": "estimado (heuristicas pricing/emision)",
        },
    }


@app.get("/ready")
def ready():
    try:
        with get_connection() as conn:
            conn.execute("SELECT 1")
        return {"ready": True, "database": "connected", "service": "enruta-api"}
    except Exception:
        logging.getLogger(__name__).exception("Ready check failed")
        return JSONResponse(
            status_code=503,
            content={"ready": False, "database": "unavailable", "service": "enruta-api"},
        )


@app.get("/provincias", response_model=list[ProvinciaResponse])
def list_provincias():
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM provincias ORDER BY nombre").fetchall()
    return [ProvinciaResponse(**dict(r)) for r in rows]
