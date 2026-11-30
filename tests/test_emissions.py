import sys

sys.path.insert(0, ".")

from src.emissions import estimate_co2_kg


def test_estimate_co2_kg_default():
    r = estimate_co2_kg(100)
    assert r["co2_kg"] == 0.78
    assert r["procedencia"] == "estimado:heuristica_factor_emision"
    assert r["calibrado"] is False
    assert "factor_version" in r


def test_estimate_co2_kg_env_override(monkeypatch):
    monkeypatch.setenv("ENRUTA_CO2_KG_PER_KM", "0.2")
    r = estimate_co2_kg(100)
    assert r["co2_kg"] == 20.0
    assert r["factor_kg_per_km"] == 0.2
