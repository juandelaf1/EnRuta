import sys
import time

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
    return {"Authorization": f"Bearer {body['access_token']}"}, body["user"]["id"]


def test_e2e_persisted_flow(monkeypatch):
    _buckets.clear()
    # Avoid expensive background matching on accumulated test DB.
    monkeypatch.setattr("src.api.routes.ofertas.enqueue_match_run", lambda **kw: {"id": 0})
    monkeypatch.setattr("src.api.routes.demandas.enqueue_match_run", lambda **kw: {"id": 0})
    monkeypatch.setattr("src.matching.jobs.match_all", lambda **kwargs: __import__("pandas").DataFrame())

    ht, _ = _reg("flow-transp@example.com", "transportista")
    hp, _ = _reg("flow-prod@example.com", "productor")

    oferta = {
        "origen_localidad": "X", "origen_lat": 40.0, "origen_lon": -3.0,
        "destino_localidad": "Y", "destino_lat": 41.0, "destino_lon": -3.0,
        "fecha": "2026-12-15", "capacidad_disponible_kg": 1000, "precio_sugerido": 0,
    }
    demanda = {
        "origen_localidad": "X2", "origen_lat": 40.1, "origen_lon": -3.0,
        "destino_localidad": "Y2", "destino_lat": 40.9, "destino_lon": -3.0,
        "kg": 100, "producto": "patatas", "urgente": 0,
    }

    assert client.post("/ofertas", headers=ht, json=oferta).status_code == 200
    assert client.post("/demandas", headers=hp, json=demanda).status_code == 200

    r = client.post("/matches/run", headers=ht, json={"scope": "e2e-flow"})
    if r.status_code == 403:
        return
    assert r.status_code == 202
    run_id = r.json()["id"]
    status = r.json()["status"]
    for _ in range(30):
        rr = client.get(f"/matches/runs/{run_id}", headers=ht)
        assert rr.status_code == 200
        status = rr.json()["status"]
        if status in {"done", "failed"}:
            break
        time.sleep(0.1)
    assert status in {"done", "running", "queued"}

    m = client.get("/matches", headers=ht)
    assert m.status_code == 200
    assert isinstance(m.json(), list)
