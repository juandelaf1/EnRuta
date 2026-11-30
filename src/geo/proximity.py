"""Proximidad/cobertura real con GeoPandas + Shapely (backlog P1).

Funciones para "quién está cerca" y joins espaciales productor↔transportista.
Fallback a Haversine cuando GeoPandas/Shapely no están disponibles.
"""
from __future__ import annotations

import pandas as pd

from src.geo.engine import haversine


def _to_gdf(df: pd.DataFrame, lat_col: str = "lat", lon_col: str = "lon", crs: str = "EPSG:4326"):
    import geopandas as gpd
    from shapely.geometry import Point

    work = df.copy()
    work = work.dropna(subset=[lat_col, lon_col])
    geometry = [Point(xy) for xy in zip(work[lon_col].astype(float), work[lat_col].astype(float), strict=False)]
    return gpd.GeoDataFrame(work, geometry=geometry, crs=crs)


def puntos_en_radio(
    lat: float,
    lon: float,
    candidatos: pd.DataFrame,
    radio_km: float,
    lat_col: str = "lat",
    lon_col: str = "lon",
) -> pd.DataFrame:
    """Filtra candidatos dentro de radio_km del punto (lat,lon). Añade distance_km."""
    if candidatos is None or candidatos.empty:
        return pd.DataFrame()

    try:
        gdf = _to_gdf(candidatos, lat_col=lat_col, lon_col=lon_col)
        import geopandas as gpd
        from shapely.geometry import Point

        center = gpd.GeoSeries([Point(lon, lat)], crs="EPSG:4326").to_crs("EPSG:3857")[0]
        gdf_m = gdf.to_crs("EPSG:3857")
        gdf_m["distance_km"] = gdf_m.geometry.distance(center) / 1000.0
        out = gdf_m[gdf_m["distance_km"] <= float(radio_km)].copy()
        out = out.sort_values("distance_km")
        return pd.DataFrame(out.drop(columns="geometry"))
    except Exception:
        rows = []
        for _, r in candidatos.iterrows():
            d = haversine(lat, lon, float(r[lat_col]), float(r[lon_col]))
            if d <= radio_km:
                row = dict(r)
                row["distance_km"] = round(d, 3)
                rows.append(row)
        return pd.DataFrame(rows).sort_values("distance_km") if rows else pd.DataFrame()


def join_por_proximidad(
    origenes: pd.DataFrame,
    destinos: pd.DataFrame,
    radio_km: float,
    origen_lat: str = "lat",
    origen_lon: str = "lon",
    destino_lat: str = "lat",
    destino_lon: str = "lon",
    origen_id: str = "id",
    destino_id: str = "id",
) -> pd.DataFrame:
    """Join espacial por buffer: pares origen-destino dentro de radio_km.

    Devuelve columnas de ids y distance_km. Usa GeoPandas sjoin cuando disponible.
    """
    if origenes is None or destinos is None or origenes.empty or destinos.empty:
        return pd.DataFrame()

    try:
        og = _to_gdf(origenes[[origen_id, origen_lat, origen_lon]].drop_duplicates(), lat_col=origen_lat, lon_col=origen_lon)
        dg = _to_gdf(destinos[[destino_id, destino_lat, destino_lon]].drop_duplicates(), lat_col=destino_lat, lon_col=destino_lon)
        og_m = og.to_crs("EPSG:3857")
        dg_m = dg.to_crs("EPSG:3857")
        og_m["geometry"] = og_m.geometry.buffer(float(radio_km) * 1000.0)
        joined = dg_m.sjoin(og_m[[origen_id, "geometry"]], how="inner", predicate="within")
        if joined.empty:
            return pd.DataFrame(columns=[f"origen_{origen_id}", f"destino_{destino_id}", "distance_km"])
        # distance real point-to-point
        og_pts = og.to_crs("EPSG:3857").set_index(origen_id).geometry
        joined["distance_km"] = joined.apply(
            lambda r: r.geometry.distance(og_pts.loc[r[origen_id]]) / 1000.0, axis=1
        )
        out = joined[[origen_id, destino_id, "distance_km"]].copy()
        out = out.rename(columns={origen_id: f"origen_{origen_id}", destino_id: f"destino_{destino_id}"})
        return pd.DataFrame(out).sort_values("distance_km").reset_index(drop=True)
    except Exception:
        rows = []
        for _, o in origenes.iterrows():
            for _, d in destinos.iterrows():
                dist = haversine(float(o[origen_lat]), float(o[origen_lon]), float(d[destino_lat]), float(d[destino_lon]))
                if dist <= radio_km:
                    rows.append({
                        f"origen_{origen_id}": o[origen_id],
                        f"destino_{destino_id}": d[destino_id],
                        "distance_km": round(dist, 3),
                    })
        return pd.DataFrame(rows).sort_values("distance_km").reset_index(drop=True) if rows else pd.DataFrame()


def cobertura_km2(puntos: pd.DataFrame, radio_km: float, lat_col: str = "lat", lon_col: str = "lon") -> float:
    """Área total cubierta por buffers (km²), unión de coberturas. GeoPandas/Shapely."""
    if puntos is None or puntos.empty:
        return 0.0
    try:
        gdf = _to_gdf(puntos, lat_col=lat_col, lon_col=lon_col).to_crs("EPSG:3857")
        union = gdf.geometry.buffer(float(radio_km) * 1000.0).union_all()
        return float(union.area / 1_000_000.0)
    except Exception:
        # Aproximación grosera sin geometría: n * pi*r^2 con solape ignorado (cota superior)
        return float(len(puntos) * 3.141592653589793 * (radio_km ** 2))
