import sys

sys.path.insert(0, ".")

from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from src.api.main import app

client = TestClient(app)


def _base_payload(**overrides):
    payload = {
        "ofertas": [
            {
                "id": 1,
                "origen_localidad": "A",
                "origen_lat": 40.0,
                "origen_lon": -3.0,
                "destino_localidad": "B",
                "destino_lat": 41.0,
                "destino_lon": -3.0,
                "capacidad_disponible_kg": 1000,
                "transportista": "T1",
            }
        ],
        "demandas": [
            {
                "id": 10,
                "origen_localidad": "C",
                "origen_lat": 40.2,
                "origen_lon": -3.0,
                "destino_localidad": "D",
                "destino_lat": 40.8,
                "destino_lon": -3.0,
                "kg": 100,
                "producto": "naranjas",
                "productor": "P1",
            }
        ],
        "max_detour_pct": 30,
        "max_detour_km": 100,
        "top_k": 10,
    }
    payload.update(overrides)
    return payload


def test_evaluate_returns_cost_breakdown(monkeypatch):
    monkeypatch.setenv("ENRUTA_M2M_KEYS", "poolar:secret-test-key:logistics:evaluate")
    r = client.post(
        "/matches/evaluate",
        headers={"X-API-Key": "secret-test-key"},
        json=_base_payload(),
    )
    assert r.status_code == 200
    body = r.json()
    assert body["contract_version"] == "logistics-l1/0.1"
    assert body["count"] >= 1
    m = body["matches"][0]
    for k in ["coste_enruta_eur", "coste_tradicional_eur", "ahorro_eur", "ahorro_pct", "ingreso_transportista_eur"]:
        assert isinstance(m[k], (int, float)), k
    assert m["coste_tradicional_eur"] >= m["coste_enruta_eur"]
    assert m["ahorro_eur"] >= 0
    assert isinstance(m.get("procedencia_detalle"), dict)
    assert m["procedencia_detalle"].get("coste") == "estimado:pricing_heuristico"
    assert m["procedencia_detalle"].get("co2") == "estimado:heuristica_factor_emision"
    # weather not requested -> null
    assert m["weather_hazard"] is None
    assert m["recomendacion_clima"] is None
    assert "clima" not in m["procedencia_detalle"]


def test_evaluate_include_weather_mocked(monkeypatch):
    monkeypatch.setenv("ENRUTA_M2M_KEYS", "poolar:secret-test-key:logistics:evaluate")

    fake_rw = MagicMock()
    fake_rw.hazard_level = "amarillo"
    fake_rw.duration_penalty_pct = 15.0
    fake_rw.summary = "lluvia en 3/5 puntos"
    fake_rw.fuente = "skycast"

    fake_client = MagicMock()
    fake_client.get_route_weather.return_value = fake_rw
    fake_wc_cls = MagicMock(return_value=fake_client)
    monkeypatch.setattr("src.api.routes.matches.WeatherClient", fake_wc_cls)

    r = client.post(
        "/matches/evaluate",
        headers={"X-API-Key": "secret-test-key"},
        json=_base_payload(include_weather=True),
    )
    assert r.status_code == 200
    body = r.json()
    assert body["count"] >= 1
    m = body["matches"][0]
    assert m["weather_hazard"] == "amarillo"
    assert m["recomendacion_clima"] == "check_conditions"
    assert m["weather_penalty_pct"] == 15.0
    assert m["weather_fuente"] == "skycast"
    assert "skycast" in (m["weather_procedencia"] or "")
    assert m["procedencia_detalle"].get("clima") == "externo:skycast; agregacion estimada"
    fake_wc_cls.assert_called_once()
    fake_client.get_route_weather.assert_called()


def test_evaluate_weather_failure_degrades(monkeypatch):
    monkeypatch.setenv("ENRUTA_M2M_KEYS", "poolar:secret-test-key:logistics:evaluate")

    fake_client = MagicMock()
    fake_client.get_route_weather.side_effect = RuntimeError("boom")
    fake_wc_cls = MagicMock(return_value=fake_client)
    monkeypatch.setattr("src.api.routes.matches.WeatherClient", fake_wc_cls)

    r = client.post(
        "/matches/evaluate",
        headers={"X-API-Key": "secret-test-key"},
        json=_base_payload(include_weather=True),
    )
    assert r.status_code == 200
    m = r.json()["matches"][0]
    assert m["weather_hazard"] is None
    assert "RuntimeError" in (m["weather_procedencia"] or "")


def test_evaluate_rejects_oversized_batch(monkeypatch):
    monkeypatch.setenv("ENRUTA_M2M_KEYS", "poolar:secret-test-key:logistics:evaluate")
    payload = _base_payload()
    payload["ofertas"] = payload["ofertas"] * 501
    r = client.post(
        "/matches/evaluate",
        headers={"X-API-Key": "secret-test-key"},
        json=payload,
    )
    assert r.status_code == 422


def test_evaluate_rejects_invalid_top_k(monkeypatch):
    monkeypatch.setenv("ENRUTA_M2M_KEYS", "poolar:secret-test-key:logistics:evaluate")
    r = client.post(
        "/matches/evaluate",
        headers={"X-API-Key": "secret-test-key"},
        json=_base_payload(top_k=0),
    )
    assert r.status_code == 422


def test_evaluate_e2e_correlation_and_m2m(monkeypatch):
    monkeypatch.setenv("ENRUTA_M2M_KEYS", "poolar:secret-test-key:logistics:evaluate")
    cid = "cid-e2e-123"
    r = client.post(
        "/matches/evaluate",
        headers={"X-API-Key": "secret-test-key", "X-Correlation-Id": cid},
        json=_base_payload(),
    )
    assert r.status_code == 200
    assert r.headers.get("X-Correlation-Id") == cid
    body = r.json()
    assert body["contract_version"] == "logistics-l1/0.1"
    assert body["count"] >= 1
