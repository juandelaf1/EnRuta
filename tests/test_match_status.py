import sys

sys.path.insert(0, ".")

from fastapi.testclient import TestClient

from src.api.main import app
from src.api.rate_limit import _buckets
from src.database import get_connection

client = TestClient(app)


def _reg(email, tipo):
    r = client.post("/auth/register", json={"email": email, "password": "password123", "nombre": email.split("@")[0], "tipo": tipo})
    if r.status_code != 200:
        r = client.post("/auth/login", json={"email": email, "password": "password123"})
    assert r.status_code == 200
    b = r.json()
    return {"Authorization": f"Bearer {b['access_token']}"}


def test_match_status_transition(monkeypatch):
    _buckets.clear()
    monkeypatch.setattr("src.api.routes.ofertas.enqueue_match_run", lambda **kw: {"id": 0})
    monkeypatch.setattr("src.api.routes.demandas.enqueue_match_run", lambda **kw: {"id": 0})

    ht = _reg("st-t@example.com", "transportista")
    hp = _reg("st-p@example.com", "productor")
    ho = _reg("st-o@example.com", "productor")

    ro = client.post("/ofertas", headers=ht, json={"origen_localidad": "A", "origen_lat": 40.0, "origen_lon": -3.0, "destino_localidad": "B", "destino_lat": 41.0, "destino_lon": -3.0, "fecha": "2026-12-22", "capacidad_disponible_kg": 1000, "precio_sugerido": 0})
    rd = client.post("/demandas", headers=hp, json={"origen_localidad": "A2", "origen_lat": 40.1, "origen_lon": -3.0, "destino_localidad": "B2", "destino_lat": 40.9, "destino_lon": -3.0, "kg": 100, "producto": "patatas", "urgente": 0})
    assert ro.status_code == 200 and rd.status_code == 200

    with get_connection() as conn:
        row = conn.execute(
            "INSERT INTO matches (oferta_id, demanda_id, ahorro_estimado, co2_evitado_kg, score, estado, fecha_match) VALUES (?,?,?,?,?,'propuesto',datetime('now')) RETURNING id",
            (ro.json()["id"], rd.json()["id"], 1.0, 0.1, 50.0),
        ).fetchone()
        match_id = int(dict(row)["id"])

    r = client.post(f"/matches/{match_id}/status", headers=ht, json={"estado": "en_transito"})
    assert r.status_code == 200
    assert r.json()["status"] == "en_transito"

    r2 = client.post(f"/matches/{match_id}/status", headers=ho, json={"estado": "entregado"})
    assert r2.status_code == 403

    r3 = client.post(f"/matches/{match_id}/status", headers=ht, json={"estado": "bad"})
    assert r3.status_code == 422