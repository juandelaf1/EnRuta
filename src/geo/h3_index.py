"""Indexación H3 (P2 backlog) con fallback explícito.

Usa h3 v4 si está instalado. Si no, expone H3_AVAILABLE=False y funciones
que lanzan RuntimeError con mensaje claro (no inventa indexación).
"""
from __future__ import annotations

from typing import Any

try:
    import h3 as _h3  # type: ignore

    H3_AVAILABLE = True
except Exception:  # pragma: no cover
    _h3 = None
    H3_AVAILABLE = False


def _require_h3():
    if not H3_AVAILABLE:
        raise RuntimeError("h3 no instalado; instala dependencia opcional h3 para indexación H3")


def latlon_to_cell(lat: float, lon: float, resolution: int = 9) -> str:
    _require_h3()
    # h3 v4 API
    if hasattr(_h3, "latlng_to_cell"):
        return str(_h3.latlng_to_cell(lat, lon, resolution))
    return str(_h3.geo_to_h3(lat, lon, resolution))  # v3 compat


def cell_to_latlon(cell: str) -> tuple[float, float]:
    _require_h3()
    if hasattr(_h3, "cell_to_latlng"):
        lat, lon = _h3.cell_to_latlng(cell)
        return float(lat), float(lon)
    lat, lon = _h3.h3_to_geo(cell)
    return float(lat), float(lon)


def grid_disk(cell: str, k: int = 1) -> list[str]:
    _require_h3()
    if hasattr(_h3, "grid_disk"):
        return [str(c) for c in _h3.grid_disk(cell, k)]
    return [str(c) for c in _h3.k_ring(cell, k)]


def prefilter_by_h3(
    origin_lat: float,
    origin_lon: float,
    candidates: list[dict[str, Any]],
    resolution: int = 9,
    k_ring: int = 1,
    lat_key: str = "lat",
    lon_key: str = "lon",
) -> list[dict[str, Any]]:
    """Prefiltro rápido por celdas H3 vecinas. Requiere h3 instalado."""
    _require_h3()
    origin_cell = latlon_to_cell(origin_lat, origin_lon, resolution)
    allowed = set(grid_disk(origin_cell, k_ring))
    out = []
    for c in candidates:
        try:
            cell = latlon_to_cell(float(c[lat_key]), float(c[lon_key]), resolution)
        except Exception:
            continue
        if cell in allowed:
            item = dict(c)
            item["h3_cell"] = cell
            out.append(item)
    return out