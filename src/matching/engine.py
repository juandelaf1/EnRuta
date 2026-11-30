import sys

sys.path.insert(0, ".")
import functools

import pandas as pd

from src.database import get_connection, read_sql
from src.emissions import estimate_co2_kg
from src.geo.engine import distancia_optima, haversine


@functools.lru_cache(maxsize=10000)
def cached_distancia(lat1, lon1, lat2, lon2):
    return distancia_optima(lat1, lon1, lat2, lon2)


def _log(verbose, *args, **kwargs):
    if verbose:
        print(*args, **kwargs)


def compute_matches(ofertas, demandas, max_detour_pct=20, max_detour_km=50, top_k=2000, verbose=False):
    """Núcleo puro de matching (sin DB): ofertas x demandas -> DataFrame de matches.

    Entradas: DataFrames (o iterables compatibles con .iterrows()/campos) con los campos
    usados por el motor (ids, coords origen/destino, kg/capacidad, nombres/ruta/producto, urgente).
    Salida: DataFrame ordenado por score (mismo esquema que produce match_all), sin persistir.
    Pensado para uso stateless/acoplable (Poolar L1).
    """
    if ofertas is None or demandas is None or len(ofertas) == 0 or len(demandas) == 0:
        return pd.DataFrame()

    _log(verbose, f"[Match] Evaluando {len(ofertas)} ofertas x {len(demandas)} demandas con Haversine...")

    candidates = []
    for _, of in ofertas.iterrows():
        for _, de in demandas.iterrows():
            if of["capacidad_disponible_kg"] < de["kg"]:
                continue

            h_transp = haversine(of["origen_lat"], of["origen_lon"],
                                 of["destino_lat"], of["destino_lon"])
            if h_transp == 0:
                continue

            h_desvio = (
                haversine(of["origen_lat"], of["origen_lon"],
                          de["origen_lat"], de["origen_lon"])
                + haversine(de["origen_lat"], de["origen_lon"],
                            de["destino_lat"], de["destino_lon"])
                + haversine(de["destino_lat"], de["destino_lon"],
                            of["destino_lat"], of["destino_lon"])
            )
            extra = h_desvio - h_transp
            if extra < 0:
                extra = 0
            detour_pct = (extra / h_transp) * 100
            extra_km_hav = extra

            # Filtro rápido con Haversine (generoso, 2x los límites)
            if extra > max_detour_km * 2 and detour_pct > max_detour_pct * 2:
                continue

            score_hav = 100 - detour_pct
            cap_ratio = de["kg"] / of["capacidad_disponible_kg"]
            if cap_ratio > 0.8:
                score_hav += 10
            if de.get("urgente"):
                score_hav += 15

            candidates.append({
                "oferta_id": int(of["id"]),
                "demanda_id": int(de["id"]),
                "transportista": of.get("transportista", ""),
                "productor": de.get("productor", ""),
                "producto": de.get("producto", ""),
                "ruta": f"{of.get('origen_localidad','')} -> {of.get('destino_localidad','')}",
                "h_orig_lat": of["origen_lat"], "h_orig_lon": of["origen_lon"],
                "h_dest_lat": of["destino_lat"], "h_dest_lon": of["destino_lon"],
                "p_orig_lat": de["origen_lat"], "p_orig_lon": de["origen_lon"],
                "p_dest_lat": de["destino_lat"], "p_dest_lon": de["destino_lon"],
                "extra_km_hav": round(extra_km_hav, 1),
                "detour_pct_hav": round(detour_pct, 1),
                "score_hav": round(score_hav, 1),
                "capacidad_usada_pct": round(cap_ratio * 100, 1),
            })

    if not candidates:
        _log(verbose, "[Match] Sin candidatos tras filtro Haversine")
        return pd.DataFrame()

    df_candidates = pd.DataFrame(candidates).sort_values("score_hav", ascending=False)
    _log(verbose, f"[Match] {len(df_candidates)} candidatos, usando top {top_k}")

    top = df_candidates.head(top_k)
    matches = []
    for i, (_, row) in enumerate(top.iterrows()):
        if verbose and i % 200 == 0:
            print(f"  ... {i}/{min(top_k, len(top))}", end="\r")

        factor_carretera = 1.3

        ruta_directa_km = haversine(row["h_orig_lat"], row["h_orig_lon"],
                                     row["h_dest_lat"], row["h_dest_lon"]) * factor_carretera

        # Ruta con desvío: origen -> pickup -> dropoff -> destino
        ruta_desvio_km = (
            haversine(row["h_orig_lat"], row["h_orig_lon"],
                      row["p_orig_lat"], row["p_orig_lon"])
            + haversine(row["p_orig_lat"], row["p_orig_lon"],
                        row["p_dest_lat"], row["p_dest_lon"])
            + haversine(row["p_dest_lat"], row["p_dest_lon"],
                        row["h_dest_lat"], row["h_dest_lon"])
        ) * factor_carretera

        if ruta_directa_km == 0:
            continue

        extra_km = ruta_desvio_km - ruta_directa_km
        if extra_km < 0:
            extra_km = 0

        detour_pct = (extra_km / ruta_directa_km) * 100

        if extra_km > max_detour_km and detour_pct > max_detour_pct:
            continue

        score = 100 - detour_pct
        cap_ratio = row["capacidad_usada_pct"] / 100
        if cap_ratio > 0.8:
            score += 10
        if row.get("urgente", False):
            score += 15

        co2_info = estimate_co2_kg(ruta_directa_km)

        matches.append({
            "oferta_id": int(row["oferta_id"]),
            "demanda_id": int(row["demanda_id"]),
            "transportista": row["transportista"],
            "productor": row["productor"],
            "producto": row["producto"],
            "ruta": row["ruta"],
            "ruta_original_km": round(ruta_directa_km, 1),
            "extra_km": round(extra_km, 1),
            "detour_pct": round(detour_pct, 1),
            "score": round(score, 1),
            "ahorro_co2_kg": co2_info["co2_kg"],
            "capacidad_usada_pct": round(cap_ratio * 100, 1),
            "fuente": "haversine_1.3x",
        })

    if verbose:
        print()
    df = pd.DataFrame(matches)
    if df.empty:
        _log(verbose, "[Match] No se encontraron matches")
        return df
    return df.sort_values("score", ascending=False)


def match_all(max_detour_pct=20, max_detour_km=50, top_k=2000):
    ofertas = read_sql("""
        SELECT o.*,
               COALESCE(t.nombre, u.nombre) as transportista,
               COALESCE(t.capacidad_kg, 1000) as capacidad_kg
        FROM ofertas o
        LEFT JOIN transportistas t ON o.transportista_id = t.id
        LEFT JOIN usuarios u ON o.transportista_id = u.id
        WHERE o.activa = 1
    """)

    demandas = read_sql("""
        SELECT d.*,
               COALESCE(p.nombre, u.nombre) as productor,
               COALESCE(p.tipo, 'general') as producto_tipo
        FROM demandas d
        LEFT JOIN productores p ON d.productor_id = p.id
        LEFT JOIN usuarios u ON d.productor_id = u.id
        WHERE d.activa = 1
    """)

    if ofertas.empty or demandas.empty:
        return pd.DataFrame()

    df = compute_matches(
        ofertas,
        demandas,
        max_detour_pct=max_detour_pct,
        max_detour_km=max_detour_km,
        top_k=top_k,
        verbose=True,
    )

    oferta_ids = tuple(int(x) for x in ofertas["id"].dropna().tolist()) if "id" in ofertas.columns else ()
    demanda_ids = tuple(int(x) for x in demandas["id"].dropna().tolist()) if "id" in demandas.columns else ()

    with get_connection() as conn:
        # Scope delete to active sets being recomputed, avoiding unrelated pending rows.
        if oferta_ids:
            placeholders = ",".join("?" for _ in oferta_ids)
            conn.execute(
                f"DELETE FROM matches WHERE estado = 'pendiente' AND oferta_id IN ({placeholders})",  # noqa: S608
                oferta_ids,
            )
        if demanda_ids:
            placeholders = ",".join("?" for _ in demanda_ids)
            conn.execute(
                f"DELETE FROM matches WHERE estado = 'pendiente' AND demanda_id IN ({placeholders})",  # noqa: S608
                demanda_ids,
            )
        if not df.empty:
            conn.executemany(
                "INSERT INTO matches (oferta_id, demanda_id, ahorro_estimado, co2_evitado_kg, score) VALUES (?, ?, ?, ?, ?)",
                [
                    (int(row["oferta_id"]), int(row["demanda_id"]), row["extra_km"], row["ahorro_co2_kg"], row["score"])
                    for _, row in df.iterrows()
                ],
            )

    if df.empty:
        _log(True, "[Match] No se encontraron matches (pending scope limpiado)")
        return df

    print(f"[Match] {len(df)} matches (mejor score: {df.iloc[0]['score']})")
    return df


if __name__ == "__main__":
    df = match_all(top_k=500)
    if not df.empty:
        top = df.head(10)
        for _, r in top.iterrows():
            print(f"  {r['score']:>5}  {r['extra_km']:>5}km  {r['ahorro_co2_kg']:>5}kg  {r['ruta'][:30]:<30}  {r['producto'][:18]:<18}")
        print(f"\nTotal: {len(df)} matches | CO2 total: {df['ahorro_co2_kg'].sum():.0f}kg")
