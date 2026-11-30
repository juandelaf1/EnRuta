from fastapi import APIRouter, Depends, HTTPException

from src import pricing
from src.api.auth import UserInDB
from src.api.deps import get_current_user_dep
from src.database import get_connection
from src.geo.engine import haversine

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/overview")
def overview(user: UserInDB = Depends(get_current_user_dep)):
    is_admin = user.tipo == "admin"
    with get_connection() as conn:
        if is_admin:
            ofertas = conn.execute("SELECT COUNT(*) AS n FROM ofertas WHERE activa=1").fetchone()["n"]
            demandas = conn.execute("SELECT COUNT(*) AS n FROM demandas WHERE activa=1").fetchone()["n"]
            matches_count = conn.execute("SELECT COUNT(*) AS n FROM matches").fetchone()["n"]
            productores = conn.execute("SELECT COUNT(*) AS n FROM productores").fetchone()["n"]
            transportistas = conn.execute("SELECT COUNT(*) AS n FROM transportistas").fetchone()["n"]
            co2 = conn.execute("SELECT COALESCE(SUM(co2_evitado_kg),0) AS v FROM matches").fetchone()["v"]
            match_rows = conn.execute(
                """SELECT m.ahorro_estimado, m.co2_evitado_kg, d.kg,
                          o.origen_lat, o.origen_lon, o.destino_lat, o.destino_lon
                   FROM matches m
                   JOIN ofertas o ON m.oferta_id=o.id
                   JOIN demandas d ON m.demanda_id=d.id"""
            ).fetchall()
            ahorro_eur = 0.0
            for mr in match_rows:
                r = dict(mr)
                km_ruta = haversine(r["origen_lat"], r["origen_lon"], r["destino_lat"], r["destino_lon"]) * 1.3
                p = pricing.calcular_ahorro(float(r.get("kg") or 0), km_ruta, float(r.get("ahorro_estimado") or 0))
                ahorro_eur += float(p.get("ahorro_eur") or 0)
            prods_prov = conn.execute(
                """SELECT pr.nombre AS label, COUNT(*) AS value
                   FROM productores p JOIN provincias pr ON p.provincia_id = pr.id
                   GROUP BY pr.nombre ORDER BY value DESC LIMIT 12"""
            ).fetchall()
            trans_prov = conn.execute(
                """SELECT pr.nombre AS label, COUNT(*) AS value
                   FROM transportistas t JOIN provincias pr ON t.provincia_id = pr.id
                   GROUP BY pr.nombre ORDER BY value DESC LIMIT 12"""
            ).fetchall()
            tipos = conn.execute(
                """SELECT COALESCE(tipo,'otro') AS label, COUNT(*) AS value
                   FROM productores GROUP BY COALESCE(tipo,'otro') ORDER BY value DESC"""
            ).fetchall()
            scores = conn.execute(
                """SELECT CAST(score AS INTEGER) / 5 * 5 AS bucket, COUNT(*) AS value
                   FROM matches WHERE score IS NOT NULL
                   GROUP BY bucket ORDER BY bucket"""
            ).fetchall()
            top_rutas = conn.execute(
                """SELECT o.origen_localidad || ' → ' || o.destino_localidad AS label,
                          COUNT(*) AS matches, AVG(m.score) AS avg_score, COALESCE(SUM(m.co2_evitado_kg),0) AS co2
                   FROM matches m
                   JOIN ofertas o ON m.oferta_id=o.id
                   GROUP BY o.origen_localidad, o.destino_localidad
                   ORDER BY matches DESC LIMIT 10"""
            ).fetchall()
            top_co2 = conn.execute(
                """SELECT o.origen_localidad || ' → ' || o.destino_localidad AS label,
                          m.co2_evitado_kg AS co2, m.score AS score
                   FROM matches m JOIN ofertas o ON m.oferta_id=o.id
                   ORDER BY m.co2_evitado_kg DESC LIMIT 10"""
            ).fetchall()
        else:
            ofertas = conn.execute(
                "SELECT COUNT(*) AS n FROM ofertas WHERE activa=1 AND transportista_id=?", (user.id,)
            ).fetchone()["n"]
            demandas = conn.execute(
                "SELECT COUNT(*) AS n FROM demandas WHERE activa=1 AND productor_id=?", (user.id,)
            ).fetchone()["n"]
            matches_count = conn.execute(
                """SELECT COUNT(*) AS n FROM matches m
                   JOIN ofertas o ON m.oferta_id=o.id JOIN demandas d ON m.demanda_id=d.id
                   WHERE o.transportista_id=? OR d.productor_id=?""",
                (user.id, user.id),
            ).fetchone()["n"]
            productores = None
            transportistas = None
            co2 = conn.execute(
                """SELECT COALESCE(SUM(m.co2_evitado_kg),0) AS v FROM matches m
                   JOIN ofertas o ON m.oferta_id=o.id JOIN demandas d ON m.demanda_id=d.id
                   WHERE o.transportista_id=? OR d.productor_id=?""",
                (user.id, user.id),
            ).fetchone()["v"]
            user_match_rows = conn.execute(
                """SELECT m.ahorro_estimado, d.kg,
                          o.origen_lat, o.origen_lon, o.destino_lat, o.destino_lon
                   FROM matches m
                   JOIN ofertas o ON m.oferta_id=o.id JOIN demandas d ON m.demanda_id=d.id
                   WHERE o.transportista_id=? OR d.productor_id=?""",
                (user.id, user.id),
            ).fetchall()
            ahorro_eur = 0.0
            for mr in user_match_rows:
                r = dict(mr)
                km_ruta = haversine(r["origen_lat"], r["origen_lon"], r["destino_lat"], r["destino_lon"]) * 1.3
                p = pricing.calcular_ahorro(float(r.get("kg") or 0), km_ruta, float(r.get("ahorro_estimado") or 0))
                ahorro_eur += float(p.get("ahorro_eur") or 0)
            prods_prov = []
            trans_prov = []
            tipos = []
            scores = conn.execute(
                """SELECT CAST(m.score AS INTEGER) / 5 * 5 AS bucket, COUNT(*) AS value
                   FROM matches m
                   JOIN ofertas o ON m.oferta_id=o.id JOIN demandas d ON m.demanda_id=d.id
                   WHERE (o.transportista_id=? OR d.productor_id=?) AND m.score IS NOT NULL
                   GROUP BY bucket ORDER BY bucket""",
                (user.id, user.id),
            ).fetchall()
            top_rutas = conn.execute(
                """SELECT o.origen_localidad || ' → ' || o.destino_localidad AS label,
                          COUNT(*) AS matches, AVG(m.score) AS avg_score, COALESCE(SUM(m.co2_evitado_kg),0) AS co2
                   FROM matches m
                   JOIN ofertas o ON m.oferta_id=o.id JOIN demandas d ON m.demanda_id=d.id
                   WHERE o.transportista_id=? OR d.productor_id=?
                   GROUP BY o.origen_localidad, o.destino_localidad
                   ORDER BY matches DESC LIMIT 10""",
                (user.id, user.id),
            ).fetchall()
            top_co2 = conn.execute(
                """SELECT o.origen_localidad || ' → ' || o.destino_localidad AS label,
                          m.co2_evitado_kg AS co2, m.score AS score
                   FROM matches m JOIN ofertas o ON m.oferta_id=o.id JOIN demandas d ON m.demanda_id=d.id
                   WHERE o.transportista_id=? OR d.productor_id=?
                   ORDER BY m.co2_evitado_kg DESC LIMIT 10""",
                (user.id, user.id),
            ).fetchall()

    return {
        "role": user.tipo,
        "kpis": {
            "ofertas_activas": int(ofertas or 0),
            "demandas_activas": int(demandas or 0),
            "matches": int(matches_count or 0),
            "co2_evitado_kg": round(float(co2 or 0), 2),
            "ahorro_eur": round(float(ahorro_eur or 0), 2),
            "productores": int(productores) if productores is not None else None,
            "transportistas": int(transportistas) if transportistas is not None else None,
        },
        "charts": {
            "productores_por_provincia": [dict(r) for r in prods_prov],
            "transportistas_por_provincia": [dict(r) for r in trans_prov],
            "tipos_productor": [dict(r) for r in tipos],
            "distribucion_scores": [{"label": str(int(r["bucket"])), "value": int(r["value"])} for r in scores],
            "top_rutas": [{"label": r["label"], "matches": int(r["matches"]), "avg_score": round(float(r["avg_score"] or 0), 1), "co2": round(float(r["co2"] or 0), 2)} for r in top_rutas],
            "top_co2": [{"label": r["label"], "co2": round(float(r["co2"] or 0), 2), "score": round(float(r["score"] or 0), 1)} for r in top_co2],
        },
        "procedencia": {
            "kpis": "mixto: observado (conteos BD) + estimado (co2/ahorro heuristico)",
            "fuente": "sqlite/enruta.db",
        },
    }


@router.post("/export")
def export_analytics(user: UserInDB = Depends(get_current_user_dep)):
    """Exporta tablas a Parquet para analítica DuckDB (admin)."""
    if user.tipo != "admin":
        raise HTTPException(status_code=403, detail="admin_required")
    try:
        from src.analytics.export import export_parquet

        written = export_parquet("data/analytics")
        return {"status": "ok", "files": [str(p) for p in written], "procedencia": "derivado:export_parquet_desde_sqlite"}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"analytics_export_unavailable:{type(exc).__name__}") from exc
