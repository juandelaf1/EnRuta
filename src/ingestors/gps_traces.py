"""Ingesta de trazas GPS reales (Track 4).

Soporta formatos estándar: GPX y GeoJSON (LineString/Feature/FeatureCollection).
Procedencia: observado (fuente externa, dispositivo/archivo del transportista).
No inventa datos; valida y normaliza con trazabilidad.
"""
from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from typing import Any

from src.ingestors.real_sources import IngestionBatch, SourceProvenance


def _parse_gpx(content: str) -> list[dict[str, Any]]:
    ns = {
        "gpx": "http://www.topografix.com/GPX/1/1",
        "gpx10": "http://www.topografix.com/GPX/1/0",
    }
    root = ET.fromstring(content)
    points: list[dict[str, Any]] = []
    # try GPX 1.1 then 1.0 then no namespace
    for trkpt in (
        root.findall(".//gpx:trkpt", ns)
        or root.findall(".//gpx10:trkpt", ns)
        or root.findall(".//trkpt")
    ):
        lat = trkpt.attrib.get("lat")
        lon = trkpt.attrib.get("lon")
        if lat is None or lon is None:
            continue
        ele = trkpt.findtext("gpx:ele", namespaces=ns) or trkpt.findtext("gpx10:ele", namespaces=ns) or trkpt.findtext("ele")
        time = trkpt.findtext("gpx:time", namespaces=ns) or trkpt.findtext("gpx10:time", namespaces=ns) or trkpt.findtext("time")
        points.append({
            "lat": float(lat),
            "lon": float(lon),
            "ele_m": float(ele) if ele else None,
            "ts": time,
        })
    return points


def _parse_geojson(content: str) -> list[dict[str, Any]]:
    obj = json.loads(content)
    coords: list[list[float]] = []
    t = obj.get("type")
    if t == "LineString":
        coords = obj.get("coordinates", [])
    elif t == "Feature":
        geom = obj.get("geometry") or {}
        if geom.get("type") == "LineString":
            coords = geom.get("coordinates", [])
    elif t == "FeatureCollection":
        for feat in obj.get("features", []):
            geom = (feat or {}).get("geometry") or {}
            if geom.get("type") == "LineString":
                coords.extend(geom.get("coordinates", []))
    points = []
    for c in coords:
        if not isinstance(c, (list, tuple)) or len(c) < 2:
            continue
        lon, lat = float(c[0]), float(c[1])
        ele = float(c[2]) if len(c) > 2 else None
        points.append({"lat": lat, "lon": lon, "ele_m": ele, "ts": None})
    return points


def parse_trace(content: str, fmt: str) -> list[dict[str, Any]]:
    fmt = (fmt or "").lower().strip()
    if fmt in {"gpx", "application/gpx+xml"}:
        return _parse_gpx(content)
    if fmt in {"geojson", "json", "application/geo+json", "application/json"}:
        return _parse_geojson(content)
    raise ValueError(f"Formato de traza no soportado: {fmt}")


def ingest_trace_file(
    content: str,
    fmt: str,
    *,
    source: str,
    actor_id: str | int | None = None,
    fecha_observacion: str | None = None,
    correlation_id: str | None = None,
) -> IngestionBatch:
    points = parse_trace(content, fmt)
    prov = SourceProvenance(
        tipo="observado",
        fuente=source,
        fecha_observacion=fecha_observacion,
        metodo=f"gps_trace:{fmt.lower()}",
        version="v1",
    )
    records = [{"actor_id": actor_id, **p} for p in points]
    return IngestionBatch(
        source=source,
        entity="gps_traces",
        records=records,
        provenance=prov,
        correlation_id=correlation_id,
    )