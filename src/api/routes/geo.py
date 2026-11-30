import os

import pandas as pd
import requests
from fastapi import APIRouter, Depends, HTTPException, Query

from src.api.auth import UserInDB
from src.api.deps import get_current_user_dep
from src.database import get_connection
from src.geo.proximity import puntos_en_radio

router = APIRouter(prefix="/geo", tags=["geo"])


@router.get("/geocode")
def geocode(
    q: str = Query(..., min_length=2, max_length=120),
    limit: int = Query(default=5, ge=1, le=10),
    user: UserInDB = Depends(get_current_user_dep),
):
    """Geocodifica una localidad usando Nominatim (OSM). Uso interactivo."""
    base = os.getenv("NOMINATIM_URL", "https://nominatim.openstreetmap.org/search")
    try:
        r = requests.get(
            base,
            params={"q": q, "format": "jsonv2", "limit": limit, "addressdetails": 1},
            headers={"User-Agent": "EnRuta/0.1 (logistica colaborativa rural)"},
            timeout=10,
        )
        r.raise_for_status()
        data = r.json()
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"geocode_failed:{type(exc).__name__}") from exc

    results = []
    for item in data if isinstance(data, list) else []:
        try:
            results.append(
                {
                    "label": item.get("display_name", q),
                    "lat": float(item["lat"]),
                    "lon": float(item["lon"]),
                    "type": item.get("type"),
                }
            )
        except Exception:
            continue
    return {
        "query": q,
        "results": results,
        "procedencia": "externo:openstreetmap/nominatim (observado por fuente externa, sin garantia SLA)",
    }


@router.get("/nearby")
def nearby(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    radio_km: float = Query(default=25, gt=0, le=200),
    tipo: str = Query(default="ofertas", pattern="^(ofertas|demandas|productores|transportistas)$"),
    limit: int = Query(default=50, ge=1, le=200),
    user: UserInDB = Depends(get_current_user_dep),
):
    """Búsqueda de proximidad/cobertura real (GeoPandas+Shapely, fallback Haversine)."""
    table_map = {
        "ofertas": ("ofertas", "origen_lat", "origen_lon"),
        "demandas": ("demandas", "origen_lat", "origen_lon"),
        "productores": ("productores", "lat", "lon"),
        "transportistas": ("transportistas", "lat", "lon"),
    }
    table, lat_col, lon_col = table_map[tipo]
    with get_connection() as conn:
        rows = conn.execute(f"SELECT * FROM {table} LIMIT 2000").fetchall()  # noqa: S608 - allowlist
    df = pd.DataFrame([dict(r) for r in rows])
    if df.empty:
        return {"tipo": tipo, "radio_km": radio_km, "count": 0, "items": [], "procedencia": "estimado:proximidad_geoespacial"}
    out = puntos_en_radio(lat, lon, df, radio_km=radio_km, lat_col=lat_col, lon_col=lon_col)
    items = out.head(limit).to_dict(orient="records")
    return {
        "tipo": tipo,
        "radio_km": radio_km,
        "count": len(items),
        "items": items,
        "procedencia": "estimado:proximidad_geoespacial (geopandas/shapely|haversine_fallback)",
    }
