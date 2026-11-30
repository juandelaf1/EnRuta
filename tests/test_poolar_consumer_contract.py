"""Mock Poolar consumer contract test.

Simula el comportamiento mínimo esperado de un adaptador Poolar L1:
- descubre capabilities/contract_version
- envía X-Correlation-Id
- autentica por M2M scope logistics:evaluate
- consume /matches/evaluate y tolera degradación weather
"""

import sys

sys.path.insert(0, ".")

from fastapi.testclient import TestClient

from src.api.main import app
from src.api.rate_limit import _buckets

client = TestClient(app)


def _m2m_headers(monkeypatch, cid="poolar-cid-1"):
    monkeypatch.setenv("ENRUTA_M2M_KEYS", "poolar:secret-test-key:logistics:evaluate")
    return {"X-API-Key": "secret-test-key", "X-Correlation-Id": cid}


def test_poolar_discovers_contract_and_evaluates(monkeypatch):
    _buckets.clear()
    headers = _m2m_headers(monkeypatch)

    health = client.get("/health")
    assert health.status_code == 200
    h = health.json()
    assert h["contract_version"] == "logistics-l1/0.1"
    assert h["capabilities"]["matches_evaluate_stateless"] is True
    assert "logistics:evaluate" in h["capabilities"]["m2m_scopes"]

    payload = {
        "max_detour_pct": 15,
        "max_detour_km": 30,
        "top_k": 10,
        "ofertas": [{"id": 101, "origen_lat": 40.4168, "origen_lon": -3.7038, "destino_lat": 41.3874, "destino_lon": 2.1686, "capacidad_disponible_kg": 1200}],
        "demandas": [{"id": 501, "origen_lat": 40.48, "origen_lon": -3.36, "destino_lat": 41.2, "destino_lon": 1.8, "kg": 300, "urgente": 0}],
    }
    r = client.post("/matches/evaluate", headers=headers, json=payload)
    assert r.status_code == 200
    assert r.headers.get("x-correlation-id") == "poolar-cid-1"
    body = r.json()
    assert body["contract_version"] == "logistics-l1/0.1"
    assert body["count"] >= 1
    m = body["matches"][0]
    for k in ["oferta_id", "demanda_id", "score", "extra_km", "coste_enruta_eur", "procedencia", "procedencia_detalle"]:
        assert k in m


def test_poolar_tolerates_weather_degradation(monkeypatch):
    _buckets.clear()
    headers = _m2m_headers(monkeypatch, cid="poolar-cid-weather")

    class BadWeather:
        def get_route_weather(self, *args, **kwargs):
            raise RuntimeError("down")

    monkeypatch.setattr("src.api.routes.matches.WeatherClient", lambda *a, **k: BadWeather())
    payload = {
        "include_weather": True,
        "ofertas": [{"id": 1, "origen_lat": 40.0, "origen_lon": -3.0, "destino_lat": 41.0, "destino_lon": -3.0, "capacidad_disponible_kg": 1000}],
        "demandas": [{"id": 1, "origen_lat": 40.2, "origen_lon": -3.0, "destino_lat": 40.8, "destino_lon": -3.0, "kg": 100}],
    }
    r = client.post("/matches/evaluate", headers=headers, json=payload)
    assert r.status_code == 200
    m = r.json()["matches"][0]
    assert (m.get("weather_procedencia") or "").startswith("no_disponible:")