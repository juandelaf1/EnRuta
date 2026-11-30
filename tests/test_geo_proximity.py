import pandas as pd

from src.geo.proximity import cobertura_km2, join_por_proximidad, puntos_en_radio


def test_puntos_en_radio_filters_and_sorts():
    candidatos = pd.DataFrame([
        {"id": 1, "lat": 40.0, "lon": -3.0},
        {"id": 2, "lat": 40.1, "lon": -3.0},   # ~11km
        {"id": 3, "lat": 41.0, "lon": -3.0},   # ~111km
    ])
    out = puntos_en_radio(40.0, -3.0, candidatos, radio_km=20)
    assert set(out["id"].tolist()) == {1, 2}
    assert out.iloc[0]["id"] == 1
    assert "distance_km" in out.columns


def test_join_por_proximidad_pairs():
    origenes = pd.DataFrame([{"id": "o1", "lat": 40.0, "lon": -3.0}])
    destinos = pd.DataFrame([
        {"id": "d1", "lat": 40.05, "lon": -3.0},
        {"id": "d2", "lat": 42.0, "lon": -3.0},
    ])
    out = join_por_proximidad(origenes, destinos, radio_km=10)
    assert len(out) == 1
    assert out.iloc[0]["origen_id"] == "o1"
    assert out.iloc[0]["destino_id"] == "d1"


def test_cobertura_km2_positive():
    puntos = pd.DataFrame([{"lat": 40.0, "lon": -3.0}, {"lat": 40.01, "lon": -3.0}])
    area = cobertura_km2(puntos, radio_km=1)
    assert area > 0
