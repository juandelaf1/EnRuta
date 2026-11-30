import sys

sys.path.insert(0, ".")

from fastapi.testclient import TestClient

from src.api.main import app
from src.api.rate_limit import _buckets
from src.database import get_connection

client = TestClient(app)


def _reg(email, tipo):
    r = client.post(
        "/auth/register",
        json={"email": email, "password": "password123", "nombre": email.split("@")[0], "tipo": tipo},
    )
    if r.status_code != 200:
        r = client.post("/auth/login", json={"email": email, "password": "password123"})
    assert r.status_code == 200
    body = r.json()
    return {"Authorization": f"Bearer {body['access_token']}"}, body["user"]["id"]


def test_e2e_accept_and_correlation(monkeypatch):
    _buckets.clear()
    monkeypatch.setattr("src.api.routes.ofertas.enqueue_match_run", lambda **kw: {"id": 0})
    monkeypatch.setattr("src.api.routes.demandas.enqueue_match_run", lambda **kw: {"id": 0})

    ht, _ = _reg("acc-transp@example.com", "transportista")
    hp, _ = _reg("acc-prod@example.com", "productor")
    ho, _ = _reg("acc-outsider@example.com", "productor")

    oferta = {
        "origen_localidad": "A", "origen_lat": 40.0, "origen_lon": -3.0,
        "destino_localidad": "B", "destino_lat": 41.0, "destino_lon": -3.0,
        "fecha": "2026-12-20", "capacidad_disponible_kg": 1000, "precio_sugerido": 0,
    }
    demanda = {
        "origen_localidad": "A2", "origen_lat": 40.1, "origen_lon": -3.0,
        "destino_localidad": "B2", "destino_lat": 40.9, "destino_lon": -3.0,
        "kg": 100, "producto": "patatas", "urgente": 0,
    }
    ro = client.post("/ofertas", headers=ht, json=oferta)
    rd = client.post("/demandas", headers=hp, json=demanda)
    assert ro.status_code == 200 and rd.status_code == 200
    oferta_id = ro.json()["id"]
    demanda_id = rd.json()["id"]

    with get_connection() as conn:
        row = conn.execute(
            "INSERT INTO matches (oferta_id, demanda_id, ahorro_estimado, co2_evitado_kg, score, estado, fecha_match) VALUES (?,?,?,?,?,'propuesto',datetime('now')) RETURNING id",
            (oferta_id, demanda_id, 10.0, 1.0, 80.0),
        ).fetchone()
        match_id = int(dict(row)["id"])

    # Correlation ID echoed
    cid = "test-cid-e2e-123"
    ok = client.post(f"/matches/{match_id}/accept", headers={**ht, "X-Correlation-Id": cid})
    assert ok.status_code == 200
    assert ok.headers.get("x-correlation-id") == cid
    assert ok.json()["status"] == "aceptado"

    # Outsider cannot accept
    denied = client.post(f"/matches/{match_id}/accept", headers=ho)
    assert denied.status_code == 403

    # Correlation echoed on GET too
    g = client.get("/health", headers={"X-Correlation-Id": "health-cid"})
    assert g.status_code == 200
    assert g.headers.get("x-correlation-id") == "health-cid"
