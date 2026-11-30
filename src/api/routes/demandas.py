
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query

from src import pricing
from src.api.auth import UserInDB
from src.api.deps import get_current_user_dep
from src.api.models import DemandaCreate, DemandaPublicResponse, DemandaResponse
from src.api.rate_limit import rate_limit
from src.database import get_connection
from src.geo.engine import haversine
from src.matching.jobs import enqueue_match_run

router = APIRouter(prefix="/demandas", tags=["demandas"])


@router.get("", response_model=list[DemandaResponse], deprecated=True, description="Legacy: expone IDs internos y coordenadas exactas. Usar GET /demandas/public para descubrimiento público.")
def list_demandas(
    activas: bool = True,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    procedencia_tipo: str | None = Query(default=None, max_length=40),
):
    with get_connection() as conn:
        if procedencia_tipo:
            rows = conn.execute(
                "SELECT * FROM demandas WHERE activa = ? AND procedencia_tipo = ? ORDER BY urgente DESC, id DESC LIMIT ? OFFSET ?",
                (1 if activas else 0, procedencia_tipo, limit, offset),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM demandas WHERE activa = ? ORDER BY urgente DESC, id DESC LIMIT ? OFFSET ?",
                (1 if activas else 0, limit, offset),
            ).fetchall()
    return [DemandaResponse(**dict(r)) for r in rows]


@router.post("", response_model=DemandaResponse)
def create_demanda(
    data: DemandaCreate,
    user: UserInDB = Depends(get_current_user_dep),
    background_tasks: BackgroundTasks = None,
    _rl: None = Depends(rate_limit("ENRUTA_WRITE_RATE_LIMIT", "30/minute")),
):
    if user.tipo not in ("productor", "ambos"):
        raise HTTPException(status_code=403, detail="Solo productores pueden crear demandas")
    if data.procedencia_tipo in {"observado", "real_node", "calibrated_synthetic", "mixto"} and user.tipo != "admin":
        raise HTTPException(status_code=403, detail="procedencia_tipo_restringido")
    km_aprox = haversine(data.origen_lat, data.origen_lon, data.destino_lat, data.destino_lon) * 1.3
    coste = pricing.coste_estimado_demanda(data.kg, km_aprox)
    with get_connection() as conn:
        next_id = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM demandas").fetchone()[0]
        conn.execute(
            """INSERT INTO demandas
               (id, productor_id, origen_localidad, origen_lat, origen_lon,
                destino_localidad, destino_lat, destino_lon, kg, producto, urgente, activa,
                procedencia_tipo, source_id, observed_at, model_version)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?, ?, ?)""",
            (
                next_id,
                user.id,
                data.origen_localidad,
                data.origen_lat,
                data.origen_lon,
                data.destino_localidad,
                data.destino_lat,
                data.destino_lon,
                data.kg,
                data.producto,
                data.urgente,
                data.procedencia_tipo,
                data.source_id,
                data.observed_at,
                data.model_version,
            ),
        )
        conn.execute(
            "INSERT INTO entity_provenance (entity_type, entity_id, procedencia_tipo, source_id, observed_at, model_version) VALUES (?,?,?,?,?,?)",
            ("demanda", next_id, data.procedencia_tipo, data.source_id, data.observed_at, data.model_version),
        )
        row = conn.execute("SELECT * FROM demandas WHERE id = ?", (next_id,)).fetchone()
    resp = dict(row)
    resp["coste_enruta_eur"] = coste["coste_enruta_eur"]
    resp["coste_tradicional_eur"] = coste["coste_tradicional_eur"]
    resp["ahorro_eur"] = coste["ahorro_eur"]
    enqueue_match_run(created_by=user.id, scope="global", background_tasks=background_tasks)
    return DemandaResponse(**resp)


def _round_coord(value: float, decimals: int = 2) -> float:
    """Reduce precisión de coordenadas para exposición pública (~1.1km a 2 decimales)."""
    return round(float(value), decimals)


@router.get("/public", response_model=list[DemandaPublicResponse])
def list_demandas_public(
    activas: bool = True,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    procedencia_tipo: str | None = Query(default=None, max_length=40),
):
    """Descubrimiento público: sin IDs internos de propietario ni coordenadas exactas."""
    with get_connection() as conn:
        if procedencia_tipo:
            rows = conn.execute(
                "SELECT * FROM demandas WHERE activa = ? AND procedencia_tipo = ? ORDER BY urgente DESC, id DESC LIMIT ? OFFSET ?",
                (1 if activas else 0, procedencia_tipo, limit, offset),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM demandas WHERE activa = ? ORDER BY urgente DESC, id DESC LIMIT ? OFFSET ?",
                (1 if activas else 0, limit, offset),
            ).fetchall()
    result = []
    for r in rows:
        d = dict(r)
        result.append(DemandaPublicResponse(
            id=d["id"],
            origen_localidad=d["origen_localidad"],
            origen_lat_aprox=_round_coord(d["origen_lat"]),
            origen_lon_aprox=_round_coord(d["origen_lon"]),
            destino_localidad=d["destino_localidad"],
            destino_lat_aprox=_round_coord(d["destino_lat"]),
            destino_lon_aprox=_round_coord(d["destino_lon"]),
            kg=d["kg"],
            producto=d["producto"],
            urgente=d.get("urgente", 0),
            activa=d.get("activa", 1),
            procedencia=d.get("procedencia") or "estimado (pricing_heuristico)",
            procedencia_tipo=d.get("procedencia_tipo") or "estimado",
            source_id=d.get("source_id"),
            observed_at=d.get("observed_at"),
            model_version=d.get("model_version"),
        ))
    return result


@router.get("/{demanda_id}", response_model=DemandaResponse, deprecated=True, description="Legacy: expone IDs internos y coordenadas exactas. Para detalle autenticado/propietario usar flujo autenticado cuando se versionen endpoints.")
def get_demanda(demanda_id: int):
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM demandas WHERE id = ?", (demanda_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Demanda no encontrada")
    return DemandaResponse(**dict(row))
