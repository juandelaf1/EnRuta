import json

from fastapi import APIRouter, Depends, HTTPException, Query

from src.api.auth import UserInDB
from src.api.deps import get_current_user_dep
from src.api.models import DataSourceCreate, DataSourceResponse, EntityProvenanceResponse
from src.database import get_connection

router = APIRouter(prefix="/provenance", tags=["provenance"])


def _require_admin(user: UserInDB):
    if user.tipo != "admin":
        raise HTTPException(status_code=403, detail="admin_required")


@router.get("/sources", response_model=list[DataSourceResponse])
def list_sources(user: UserInDB = Depends(get_current_user_dep), limit: int = Query(default=100, ge=1, le=500)):
    _require_admin(user)
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM data_sources ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        v = d.get("metadata_json")
        if isinstance(v, str):
            try:
                d["metadata_json"] = json.loads(v)
            except Exception:
                pass
        out.append(DataSourceResponse(**d))
    return out


@router.post("/sources", response_model=DataSourceResponse)
def create_source(data: DataSourceCreate, user: UserInDB = Depends(get_current_user_dep)):
    _require_admin(user)
    try:
        with get_connection() as conn:
            row = conn.execute(
                "INSERT INTO data_sources (source_key, name, kind, url, metadata_json) VALUES (?,?,?,?,?) RETURNING *",
                (data.source_key, data.name, data.kind, data.url, json.dumps(data.metadata_json or {})),
            ).fetchone()
    except Exception as exc:
        if "UNIQUE" in str(exc).upper() or "IntegrityError" in type(exc).__name__:
            raise HTTPException(status_code=409, detail="source_key_conflict") from exc
        raise
    d = dict(row)
    v = d.get("metadata_json")
    if isinstance(v, str):
        try:
            d["metadata_json"] = json.loads(v)
        except Exception:
            pass
    return DataSourceResponse(**d)


@router.get("/entity/{entity_type}/{entity_id}", response_model=list[EntityProvenanceResponse])
def list_entity_provenance(entity_type: str, entity_id: int, user: UserInDB = Depends(get_current_user_dep)):
    _require_admin(user)
    if entity_type not in {"oferta", "demanda", "match", "productor", "transportista"}:
        raise HTTPException(status_code=400, detail="invalid_entity_type")
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM entity_provenance WHERE entity_type = ? AND entity_id = ? ORDER BY id DESC",
            (entity_type, entity_id),
        ).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        v = d.get("calibration_params_json")
        if isinstance(v, str):
            try:
                d["calibration_params_json"] = json.loads(v)
            except Exception:
                pass
        out.append(EntityProvenanceResponse(**d))
    return out