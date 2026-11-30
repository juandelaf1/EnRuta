import sys

sys.path.insert(0, ".")

from fastapi.testclient import TestClient

from src.api.main import app
from src.api.rate_limit import _buckets

client = TestClient(app)


def _reg(email, tipo):
    r = client.post("/auth/register", json={"email": email, "password": "password123", "nombre": email.split("@")[0], "tipo": tipo})
    if r.status_code != 200:
        r = client.post("/auth/login", json={"email": email, "password": "password123"})
    assert r.status_code == 200
    body = r.json()
    return {"Authorization": f"Bearer {body['access_token']}"}


def test_evaluate_degrades_when_weather_provider_fails(monkeypatch):
    _buckets.clear()
    monkeypatch.setattr("src.api.routes.ofertas.enqueue_match_run", lambda **kw: {"id": 0})

    h = _reg("res-weather@example.com", "transportista")

    class BadWeather:
        def get_route_weather(self, *args, **kwargs):
            raise RuntimeError("boom")

    monkeypatch.setattr("src.api.routes.matches.WeatherClient", lambda *a, **k: BadWeather())

    payload = {
        "include_weather": True,
        "ofertas": [{"id": 1, "origen_lat": 40.0, "origen_lon": -3.0, "destino_lat": 41.0, "destino_lon": -3.0, "capacidad_disponible_kg": 1000, "transportista": "T"}],
        "demandas": [{"id": 1, "origen_lat": 40.2, "origen_lon": -3.0, "destino_lat": 40.8, "destino_lon": -3.0, "kg": 100, "producto": "naranjas", "productor": "P"}],
    }
    r = client.post("/matches/evaluate", headers={**h, "X-Correlation-Id": "cid-weather-fail"}, json=payload)
    assert r.status_code == 200
    assert r.headers.get("x-correlation-id") == "cid-weather-fail"
    body = r.json()
    assert body["count"] >= 1
    m = body["matches"][0]
    assert "no_disponible" in (m.get("weather_procedencia") or "")
    assert m.get("procedencia_detalle", {}).get("clima")


def test_match_run_idempotency_same_key(monkeypatch):
    _buckets.clear()
    monkeypatch.setattr("src.matching.jobs.match_all", lambda **kwargs: __import__("pandas").DataFrame())

    h = _reg("res-idem@example.com", "transportista")
    payload = {"scope": "idem-scope", "idempotency_key": "idem-key-1"}
    r1 = client.post("/matches/run", headers=h, json=payload)
    if r1.status_code == 403:
        return
    assert r1.status_code == 202
    r2 = client.post("/matches/run", headers=h, json=payload)
    assert r2.status_code == 202
    assert r1.json()["id"] == r2.json()["id"]


def test_authz_forbidden_has_correlation(monkeypatch):
    _buckets.clear()
    monkeypatch.setattr("src.api.routes.ofertas.enqueue_match_run", lambda **kw: {"id": 0})
    monkeypatch.setattr("src.api.routes.demandas.enqueue_match_run", lambda **kw: {"id": 0})

    ht = _reg("res-t@example.com", "transportista")
    hp = _reg("res-p@example.com", "productor")
    ho = _reg("res-o@example.com", "productor")

    oferta = {"origen_localidad": "A", "origen_lat": 40.0, "origen_lon": -3.0, "destino_localidad": "B", "destino_lat": 41.0, "destino_lon": -3.0, "fecha": "2026-12-21", "capacidad_disponible_kg": 1000, "precio_sugerido": 0}
    demanda = {"origen_localidad": "A2", "origen_lat": 40.1, "origen_lon": -3.0, "destino_localidad": "B2", "destino_lat": 40.9, "destino_lon": -3.0, "kg": 100, "producto": "patatas", "urgente": 0}
    ro = client.post("/ofertas", headers=ht, json=oferta)
    rd = client.post("/demandas", headers=hp, json=demanda)
    assert ro.status_code == 200 and rd.status_code == 200

    from src.database import get_connection
    with get_connection() as conn:
        row = conn.execute(
            "INSERT INTO matches (oferta_id, demanda_id, ahorro_estimado, co2_evitado_kg, score, estado, fecha_match) VALUES (?,?,?,?,?,'propuesto',datetime('now')) RETURNING id",
            (ro.json()["id"], rd.json()["id"], 1.0, 0.1, 50.0),
        ).fetchone()
        match_id = int(dict(row)["id"])

    r = client.post(f"/matches/{match_id}/accept", headers={**ho, "X-Correlation-Id": "cid-forbidden"})
    assert r.status_code == 403
    assert r.headers.get("x-correlation-id") == "cid-forbidden"
