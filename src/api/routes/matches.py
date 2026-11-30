import json
import os

import pandas as pd
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request

from src import pricing
from src.api.audit import audit_integration
from src.api.auth import UserInDB
from src.api.deps import get_current_user_dep, get_logistics_evaluate_principal
from src.api.models import (
    MatchEvalResult,
    MatchEvaluateRequest,
    MatchEvaluateResponse,
    MatchResponse,
    MatchRunRequest,
    MatchRunResponse,
    MatchStatusUpdate,
)
from src.api.rate_limit import rate_limit
from src.database import get_connection
from src.geo.engine import haversine
from src.matching.engine import compute_matches
from src.matching.jobs import enqueue_match_run
from src.weather.client import WeatherClient

router = APIRouter(prefix="/matches", tags=["matches"])


@router.get("", response_model=list[MatchResponse])
def list_matches(
    user: UserInDB = Depends(get_current_user_dep),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    procedencia_tipo: str | None = Query(default=None, max_length=40),
):
    with get_connection() as conn:
        where = "(o.transportista_id = ? OR d.productor_id = ?)"
        params: list = [user.id, user.id]
        if procedencia_tipo:
            where += " AND m.procedencia_tipo = ?"
            params.append(procedencia_tipo)
        params.extend([limit, offset])
        rows = conn.execute(
            f"""SELECT m.*, o.activa as oferta_activa, d.activa as demanda_activa,
                      o.origen_lat as o_lat, o.origen_lon as o_lon,
                      o.destino_lat as d_lat, o.destino_lon as d_lon,
                      d.kg, d.origen_lat as do_lat, d.origen_lon as do_lon,
                      d.destino_lat as dd_lat, d.destino_lon as dd_lon
               FROM matches m
               JOIN ofertas o ON m.oferta_id = o.id
               JOIN demandas d ON m.demanda_id = d.id
               WHERE {where}
               ORDER BY m.id DESC LIMIT ? OFFSET ?""",
            tuple(params),
        ).fetchall()
    result = []
    for r in rows:
        rd = dict(r)
        km_ruta = haversine(rd["o_lat"], rd["o_lon"], rd["d_lat"], rd["d_lon"]) * 1.3
        extra_km = rd.get("ahorro_estimado", 0) or 0
        kg = rd.get("kg", 0) or 0
        p = pricing.calcular_ahorro(kg, km_ruta, extra_km)
        rd["coste_enruta_eur"] = p["coste_enruta_eur"]
        rd["coste_tradicional_eur"] = p["coste_tradicional_eur"]
        rd["ahorro_eur"] = p["ahorro_eur"]
        rd["ingreso_transportista_eur"] = p["ingreso_transportista_eur"]
        result.append(MatchResponse(**rd))
    return result


def _match_run_enabled() -> bool:
    raw = os.getenv("ENRUTA_ENABLE_MATCH_RUN", "").strip().lower()
    if raw in {"1", "true", "yes", "on"}:
        return True
    if raw in {"0", "false", "no", "off"}:
        return False
    return os.getenv("ENRUTA_ENV", "").lower() != "production"


def _run_to_response(row) -> MatchRunResponse:
    d = dict(row)
    for k in ("params_json", "result_json"):
        v = d.get(k)
        if isinstance(v, str):
            try:
                d[k] = json.loads(v)
            except Exception:
                pass
    return MatchRunResponse(**d)



@router.post("/run", status_code=202, response_model=MatchRunResponse)
def run_matching(
    payload: MatchRunRequest | None = None,
    background_tasks: BackgroundTasks = None,
    user: UserInDB = Depends(get_current_user_dep),
    _rl: None = Depends(rate_limit("ENRUTA_WRITE_RATE_LIMIT", "10/minute")),
):
    """Encola ejecuci?n del matching engine (async, idempotente por scope/key)."""
    if not _match_run_enabled() and user.tipo != "admin":
        raise HTTPException(status_code=403, detail="match_run_disabled")

    req = payload or MatchRunRequest()
    run = enqueue_match_run(
        created_by=user.id,
        scope=(req.scope or "global").strip() or "global",
        idempotency_key=(req.idempotency_key or "").strip() or None,
        params={
            "max_detour_pct": req.max_detour_pct,
            "max_detour_km": req.max_detour_km,
            "top_k": req.top_k,
        },
        background_tasks=background_tasks,
    )
    return _run_to_response(run)


@router.get("/runs/{run_id}", response_model=MatchRunResponse)
def get_match_run(run_id: int, user: UserInDB = Depends(get_current_user_dep)):
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM match_runs WHERE id = ?", (run_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Match run no encontrado")
    d = dict(row)
    if user.tipo != "admin" and d.get("created_by") != user.id:
        raise HTTPException(status_code=403, detail="forbidden")
    return _run_to_response(row)


@router.get("/runs", response_model=list[MatchRunResponse])
def list_match_runs(
    user: UserInDB = Depends(get_current_user_dep),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
):
    with get_connection() as conn:
        if user.tipo == "admin":
            rows = conn.execute(
                "SELECT * FROM match_runs ORDER BY id DESC LIMIT ? OFFSET ?",
                (limit, offset),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM match_runs WHERE created_by = ? ORDER BY id DESC LIMIT ? OFFSET ?",
                (user.id, limit, offset),
            ).fetchall()
    return [_run_to_response(r) for r in rows]


@router.post("/{match_id}/accept")
def accept_match(match_id: int, request: Request, user: UserInDB = Depends(get_current_user_dep)):
    with get_connection() as conn:
        row = conn.execute(
            """SELECT m.*, o.transportista_id, d.productor_id
               FROM matches m
               JOIN ofertas o ON m.oferta_id = o.id
               JOIN demandas d ON m.demanda_id = d.id
               WHERE m.id = ?""",
            (match_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Match no encontrado")
        match_dict = dict(row)
        if user.id not in (match_dict["transportista_id"], match_dict["productor_id"]):
            raise HTTPException(status_code=403, detail="No eres parte de este match")
        prev = match_dict.get("estado")
        now = __import__("datetime").datetime.now(__import__("datetime").UTC).isoformat()
        conn.execute("UPDATE matches SET estado = 'aceptado', status_updated_at=?, accepted_at=COALESCE(accepted_at, ?) WHERE id = ?", (now, now, match_id))
        cid = getattr(request.state, "correlation_id", None)
        conn.execute("INSERT INTO match_status_history (match_id, from_status, to_status, actor_id, correlation_id) VALUES (?,?,?,?,?)", (match_id, prev, "aceptado", user.id, cid))
        conn.execute("INSERT INTO audit_log (actor_id, actor_type, event, entity_type, entity_id, correlation_id, payload_json) VALUES (?,?,?,?,?,?,?)", (user.id, user.tipo, "match_accept", "match", match_id, cid, json.dumps({"from": prev, "to": "aceptado"})))
    audit_integration(request, "logistics-l1/0.1", "ok", {"event": "match_accept", "match_id": match_id, "actor_id": user.id})
    return {"status": "aceptado", "match_id": match_id}


def _normalize_eval_body(body: dict, request: Request):
    """Dual-read: legacy root fields OR ecosystem envelope {capability_id, payload,...}."""
    if isinstance(body, dict) and body.get("capability_id") == "logistics.evaluate_matches" and isinstance(body.get("payload"), dict):
        payload = body["payload"]
        opts = payload.get("options") or {}
        legacy = {
            "ofertas": payload.get("ofertas", []),
            "demandas": payload.get("demandas", []),
            "max_detour_pct": opts.get("max_detour_pct", 20),
            "max_detour_km": opts.get("max_detour_km", 50),
            "top_k": opts.get("top_k", 500),
            "include_weather": opts.get("include_weather", False),
        }
        correlation_id = body.get("correlation_id") or request.headers.get("X-Correlation-Id") or request.headers.get("X-Request-Id") or str(uuid4())
        contract_version = body.get("contract_version") or "logistics-l1/0.1"
        return legacy, correlation_id, contract_version, True
    correlation_id = request.headers.get("X-Correlation-Id") or request.headers.get("X-Request-Id") or (body.get("correlation_id") if isinstance(body, dict) else None) or str(uuid4())
    contract_version = (body.get("contract_version") if isinstance(body, dict) else None) or "logistics-l1/0.1"
    return body if isinstance(body, dict) else {}, correlation_id, contract_version, False


@router.post("/{match_id}/status")
def update_match_status(
    match_id: int,
    payload: MatchStatusUpdate,
    request: Request,
    user: UserInDB = Depends(get_current_user_dep),
):
    with get_connection() as conn:
        row = conn.execute(
            """SELECT m.*, o.transportista_id, d.productor_id
               FROM matches m
               JOIN ofertas o ON m.oferta_id = o.id
               JOIN demandas d ON m.demanda_id = d.id
               WHERE m.id = ?""",
            (match_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Match no encontrado")
        match_dict = dict(row)
        if user.tipo != "admin" and user.id not in (match_dict["transportista_id"], match_dict["productor_id"]):
            raise HTTPException(status_code=403, detail="No eres parte de este match")
        prev = match_dict.get("estado")
        allowed = {
            "pendiente": {"aceptado","asignado","cancelado","en_transito"},
            "propuesto": {"aceptado","asignado","cancelado","en_transito"},
            "aceptado": {"asignado","en_transito","cancelado"},
            "asignado": {"en_transito","cancelado"},
            "en_transito": {"entregado","incidencia","cancelado"},
            "incidencia": {"en_transito","entregado","cancelado"},
            "entregado": set(),
            "cancelado": set(),
        }
        allowed_prev = allowed.get(prev)
        if allowed_prev is not None and payload.estado != prev and payload.estado not in allowed_prev:
            raise HTTPException(status_code=409, detail=f"invalid_status_transition:{prev}->{payload.estado}")
        now = __import__("datetime").datetime.now(__import__("datetime").UTC).isoformat()
        extra_sets = ["status_updated_at=?"]
        extra_params = [now]
        if payload.estado == "aceptado":
            extra_sets.append("accepted_at=COALESCE(accepted_at, ?)")
            extra_params.append(now)
        if payload.estado == "entregado":
            extra_sets.append("delivered_at=COALESCE(delivered_at, ?)")
            extra_params.append(now)
        if payload.estado == "cancelado":
            extra_sets.append("cancelled_at=COALESCE(cancelled_at, ?)")
            extra_params.append(now)
        conn.execute(f"UPDATE matches SET estado = ?, {', '.join(extra_sets)} WHERE id = ?", (payload.estado, *extra_params, match_id))
        cid = getattr(request.state, "correlation_id", None)
        conn.execute(
            "INSERT INTO match_status_history (match_id, from_status, to_status, actor_id, correlation_id) VALUES (?,?,?,?,?)",
            (match_id, prev, payload.estado, user.id, cid),
        )
        conn.execute(
            "INSERT INTO audit_log (actor_id, actor_type, event, entity_type, entity_id, correlation_id, payload_json) VALUES (?,?,?,?,?,?,?)",
            (user.id, user.tipo, "match_status_change", "match", match_id, cid, json.dumps({"from": prev, "to": payload.estado})),
        )
    audit_integration(
        request,
        "logistics-l1/0.1",
        "ok",
        {"event": "match_status_change", "match_id": match_id, "from": prev, "to": payload.estado, "actor_id": user.id},
    )
    return {"status": payload.estado, "match_id": match_id}


def _weather_recommendation(hazard_level: str) -> str | None:
    if hazard_level == "rojo":
        return "cancel"
    if hazard_level == "naranja":
        return "caution"
    if hazard_level == "amarillo":
        return "check_conditions"
    if hazard_level == "verde":
        return "ok"
    return None


@router.post("/evaluate", response_model=MatchEvaluateResponse)
async def evaluate_matches(
    request: Request,
    principal: dict = Depends(get_logistics_evaluate_principal),
    _rl: None = Depends(rate_limit("ENRUTA_M2M_RATE_LIMIT", "120/minute")),
):
    """Evaluación stateless (sin persistir): acoplamiento Poolar L1 / uso autónomo.

    Recibe ofertas+demandas (legacy root o envelope ecosystem) y devuelve matches explicados
    (desv?o, km, score, CO2 estimado, coste/ahorro desglosado y, opcionalmente, clima).
    No modifica la base de datos. Auth: usuario (JWT) o m2m scope logistics:evaluate.
    """
    raw = await request.json()
    legacy, correlation_id, contract_version, from_envelope = _normalize_eval_body(raw, request)
    try:
        req = MatchEvaluateRequest.model_validate(legacy) if hasattr(MatchEvaluateRequest, "model_validate") else MatchEvaluateRequest.parse_obj(legacy)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    ofertas = pd.DataFrame([o.model_dump() for o in req.ofertas])
    demandas = pd.DataFrame([d.model_dump() for d in req.demandas])
    if ofertas.empty or demandas.empty:
        audit_integration(request, contract_version, "ok", {"count": 0, "correlation_id": correlation_id, "include_weather": req.include_weather})
        return MatchEvaluateResponse(
            contract_version=contract_version, matches=[], count=0,
            capability_id="logistics.evaluate_matches", correlation_id=correlation_id,
            status="ok", data_status="estimated",
            provenance={"provider": "enruta", "engine": "haversine*1.3/simulacion-sobre-base-real"},
            result={"matches": [], "count": 0, "procedencia": "estimado; actores/datos pueden ser simulados segun origen"},
        )
    df = compute_matches(
        ofertas, demandas,
        max_detour_pct=req.max_detour_pct,
        max_detour_km=req.max_detour_km,
        top_k=req.top_k,
        verbose=False,
    )
    if df is None or df.empty:
        audit_integration(request, contract_version, "ok", {"count": 0, "correlation_id": correlation_id, "include_weather": req.include_weather})
        return MatchEvaluateResponse(
            contract_version=contract_version, matches=[], count=0,
            capability_id="logistics.evaluate_matches", correlation_id=correlation_id,
            status="ok", data_status="estimated",
            provenance={"provider": "enruta", "engine": "haversine*1.3/simulacion-sobre-base-real"},
            result={"matches": [], "count": 0, "procedencia": "estimado; actores/datos pueden ser simulados segun origen"},
        )

    kg_by_demanda = {d.id: float(d.kg) for d in req.demandas}
    oferta_by_id = {o.id: o for o in req.ofertas}

    weather_client = None
    weather_cache: dict[int, dict] = {}
    if req.include_weather:
        provider = os.getenv("ENRUTA_WEATHER_PROVIDER", "skycast")
        kwargs = {}
        if provider == "skycast":
            kwargs["base_url"] = os.getenv("SKYCAST_URL", "http://localhost:8000/api/v1")
            kwargs["api_key"] = os.getenv("SKYCAST_API_KEY", "")
        else:
            kwargs["api_key"] = os.getenv("OWM_API_KEY", "")
        weather_client = WeatherClient(provider, **kwargs)
    results = []
    for _, r in df.iterrows():
        oferta_id = int(r["oferta_id"])
        demanda_id = int(r["demanda_id"])
        km_ruta = float(r.get("ruta_original_km", 0))
        extra_km = float(r.get("extra_km", 0))
        kg = kg_by_demanda.get(demanda_id, 0.0)
        p = pricing.calcular_ahorro(kg, km_ruta, extra_km)

        weather_fields = {}
        if req.include_weather:
            if oferta_id in weather_cache:
                weather_fields = weather_cache[oferta_id]
            else:
                oferta = oferta_by_id.get(oferta_id)
                if oferta is None or weather_client is None:
                    weather_fields = {"weather_procedencia": "no_disponible: oferta no encontrada"}
                else:
                    try:
                        rw = weather_client.get_route_weather(
                            oferta.origen_lat, oferta.origen_lon,
                            oferta.destino_lat, oferta.destino_lon,
                            correlation_id=getattr(request.state, "correlation_id", None),
                        )
                        weather_fields = {
                            "weather_hazard": rw.hazard_level,
                            "recomendacion_clima": _weather_recommendation(rw.hazard_level),
                            "weather_penalty_pct": rw.duration_penalty_pct,
                            "weather_summary": rw.summary,
                            "weather_fuente": rw.fuente,
                            "weather_procedencia": f"externo:{rw.fuente}; agregacion estimada",
                        }
                    except Exception as exc:
                        weather_fields = {
                            "weather_procedencia": f"no_disponible:{type(exc).__name__}",
                        }
                weather_cache[oferta_id] = weather_fields

        procedencia_detalle = {
            "ruta": "estimado:haversine*1.3",
            "co2": "estimado:heuristica_factor_emision",
            "coste": "estimado:pricing_heuristico",
            "matching": "estimado:reglas_desvio_capacidad_urgencia",
        }
        if req.include_weather:
            procedencia_detalle["clima"] = weather_fields.get("weather_procedencia", "no_disponible")

        results.append(MatchEvalResult(
            oferta_id=oferta_id,
            demanda_id=demanda_id,
            score=float(r["score"]),
            extra_km=extra_km,
            detour_pct=float(r["detour_pct"]),
            ruta_original_km=km_ruta,
            ahorro_co2_kg=float(r["ahorro_co2_kg"]),
            capacidad_usada_pct=float(r["capacidad_usada_pct"]),
            fuente=str(r.get("fuente", "")),
            ruta=str(r.get("ruta", "")),
            producto=str(r.get("producto", "")),
            procedencia_detalle=procedencia_detalle,
            coste_enruta_eur=p["coste_enruta_eur"],
            coste_tradicional_eur=p["coste_tradicional_eur"],
            ahorro_eur=p["ahorro_eur"],
            ahorro_pct=p["ahorro_pct"],
            ingreso_transportista_eur=p["ingreso_transportista_eur"],
            **weather_fields,
        ))
    audit_integration(request, contract_version, "ok", {"count": len(results), "correlation_id": correlation_id, "include_weather": req.include_weather})
    return MatchEvaluateResponse(
        contract_version=contract_version, matches=results, count=len(results),
        capability_id="logistics.evaluate_matches", correlation_id=correlation_id,
        status="ok", data_status="estimated",
        provenance={"provider": "enruta", "engine": "haversine*1.3/simulacion-sobre-base-real"},
        result={"matches": [m.model_dump() for m in results], "count": len(results), "procedencia": "estimado; actores/datos pueden ser simulados segun origen"},
    )
