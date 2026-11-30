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
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_e2e_smoke_oferta_demanda_evaluate(monkeypatch):
    _buckets.clear()
    # Avoid expensive background matching on accumulated test DB.
    monkeypatch.setattr("src.api.routes.ofertas.enqueue_match_run", lambda **kw: {"id": 0})
    monkeypatch.setattr("src.api.routes.demandas.enqueue_match_run", lambda **kw: {"id": 0})

    ht = _reg("smoke-transp@example.com", "transportista")
    hp = _reg("smoke-prod@example.com", "productor")

    oferta = {
        "origen_localidad": "A", "origen_lat": 40.0, "origen_lon": -3.0,
        "destino_localidad": "B", "destino_lat": 41.0, "destino_lon": -3.0,
        "fecha": "2026-12-01", "capacidad_disponible_kg": 1000, "precio_sugerido": 0,
    }
    demanda = {
        "origen_localidad": "C", "origen_lat": 40.2, "origen_lon": -3.0,
        "destino_localidad": "D", "destino_lat": 40.8, "destino_lon": -3.0,
        "kg": 100, "producto": "naranjas", "urgente": 0,
    }

    r1 = client.post("/ofertas", headers=ht, json=oferta)
    assert r1.status_code == 200
    r2 = client.post("/demandas", headers=hp, json=demanda)
    assert r2.status_code == 200

    eval_payload = {
        "ofertas": [{**oferta, "id": r1.json()["id"], "transportista": "T"}],
        "demandas": [{**demanda, "id": r2.json()["id"], "productor": "P"}],
    }
    r3 = client.post("/matches/evaluate", headers=ht, json=eval_payload)
    assert r3.status_code == 200
    body = r3.json()
    assert body["contract_version"] == "logistics-l1/0.1"
    assert body["count"] >= 1
    m = body["matches"][0]
    assert m["coste_enruta_eur"] is not None
    assert m["procedencia_detalle"]["coste"] == "estimado:pricing_heuristico"
