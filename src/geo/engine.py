import logging
import math
import os

import requests

OSRM_URL = os.getenv("OSRM_URL", "https://router.project-osrm.org/route/v1/driving")
OSRM_TIMEOUT_S = float(os.getenv("OSRM_TIMEOUT_S", "10"))
logger = logging.getLogger(__name__)


def haversine(lat1, lon1, lat2, lon2):
    """Distancia en km entre dos puntos (Haversine)."""
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def osrm_route(lat1, lon1, lat2, lon2) -> dict | None:
    """Consulta OSRM para distancia real en carretera y duración."""
    try:
        url = f"{OSRM_URL}/{lon1},{lat1};{lon2},{lat2}?overview=false"
        r = requests.get(url, timeout=OSRM_TIMEOUT_S)
        if r.status_code == 200:
            data = r.json()
            if data.get("code") == "Ok" and data.get("routes"):
                route = data["routes"][0]
                return {
                    "distance_km": route["distance"] / 1000,
                    "duration_min": route["duration"] / 60,
                }
        logger.warning("OSRM non-ok response status=%s", r.status_code)
    except Exception as exc:
        logger.warning("OSRM request failed: %s", exc)
    return None


def distancia_optima(lat1, lon1, lat2, lon2) -> dict:
    """Distancia real (OSRM) con fallback a Haversine."""
    ruta = osrm_route(lat1, lon1, lat2, lon2)
    if ruta:
        ruta["fuente"] = "osrm"
        return ruta
    h = haversine(lat1, lon1, lat2, lon2)
    return {"distance_km": round(h, 2), "duration_min": round(h * 1.5, 1), "fuente": "haversine"}


def detour_ratio(transp_orig_lat, transp_orig_lon, transp_dest_lat, transp_dest_lon,
                 pickup_lat, pickup_lon, dropoff_lat, dropoff_lon) -> dict:
    """
    Calcula el desvío que supone para un transportista recoger y dejar mercancía.
    Devuelve km extra y % de desvío sobre ruta original.
    """
    directa = distancia_optima(transp_orig_lat, transp_orig_lon, transp_dest_lat, transp_dest_lon)
    if directa["distance_km"] == 0:
        return {"extra_km": 0, "detour_pct": 0, "ruta_directa_km": 0}

    # Ruta: origen -> pickup -> dropoff -> destino
    tramo1 = distancia_optima(transp_orig_lat, transp_orig_lon, pickup_lat, pickup_lon)
    tramo2 = distancia_optima(pickup_lat, pickup_lon, dropoff_lat, dropoff_lon)
    tramo3 = distancia_optima(dropoff_lat, dropoff_lon, transp_dest_lat, transp_dest_lon)

    total_desvio = tramo1["distance_km"] + tramo2["distance_km"] + tramo3["distance_km"]
    extra = total_desvio - directa["distance_km"]

    return {
        "extra_km": round(extra, 2),
        "detour_pct": round((extra / directa["distance_km"]) * 100, 1),
        "ruta_directa_km": directa["distance_km"],
        "ruta_desvio_km": round(total_desvio, 2),
    }


def cluster_puntos(puntos, radio_km=20):
    """Agrupa puntos (lat, lon) cercanos dentro de un radio (Haversine, O(n^2), compat)."""
    clusters = []
    usados = set()
    for i, (lat1, lon1) in enumerate(puntos):
        if i in usados:
            continue
        grupo = [(lat1, lon1)]
        usados.add(i)
        for j, (lat2, lon2) in enumerate(puntos):
            if j not in usados and haversine(lat1, lon1, lat2, lon2) <= radio_km:
                grupo.append((lat2, lon2))
                usados.add(j)
        clusters.append(grupo)
    return clusters


def cluster_puntos_geo(puntos, radio_km=20):
    """Agrupa puntos (lat, lon) por cobertura de buffer (GeoPandas+Shapely).

    Aporta proximidad/cobertura real en CRS métrico (backlog P1). Si GeoPandas no está
    disponible, cae al clustering Haversine para compatibilidad.
    """
    try:
        import geopandas as gpd
        from shapely.geometry import Point
    except Exception:
        return cluster_puntos(puntos, radio_km)
    if not puntos:
        return []
    gdf = gpd.GeoDataFrame(
        {"idx": list(range(len(puntos)))},
        geometry=[Point(lon, lat) for lat, lon in puntos],
        crs="EPSG:4326",
    ).to_crs("EPSG:3857")
    buffers = gdf.geometry.buffer(radio_km * 1000.0)
    used = set()
    clusters = []
    for i in range(len(gdf)):
        if i in used:
            continue
        members = gdf.index[buffers.iloc[i].contains(gdf.geometry) | gdf.geometry.within(buffers.iloc[i])]
        grupo = [puntos[j] for j in members if j not in used]
        for j in members:
            used.add(j)
        if grupo:
            clusters.append(grupo)
    return clusters
