import sys

sys.path.insert(0, ".")

from fastapi.testclient import TestClient

from src.api.main import app
from src.api.rate_limit import _buckets
from src.database import get_connection

client = TestClient(app)


def _reg(email, tipo):
    r = client.post("/auth/register", json={"email": email, "password": "password123", "nombre": "U", "tipo": tipo})
    if r.status_code != 200:
        r = client.post("/auth/login", json={"email": email, "password": "password123"})
    b = r.json()
    return {"Authorization": f"Bearer {b['access_token']}"}


def test_invalid_status_transition_returns_409(monkeypatch):
    _buckets.clear()
    monkeypatch.setattr("src.api.routes.ofertas.enqueue_match_run", lambda **kw: {"id": 0})
    monkeypatch.setattr("src.api.routes.demandas.enqueue_match_run", lambda **kw: {"id": 0})
    ht = _reg("neg-t@example.com", "transportista")
    hp = _reg("neg-p@example.com", "productor")
    ro = client.post("/ofertas", headers=ht, json={"origen_localidad": "A", "origen_lat": 40.0, "origen_lon": -3.0, "destino_localidad": "B", "destino_lat": 41.0, "destino_lon": -3.0, "fecha": "2026-12-23", "capacidad_disponible_kg": 1000, "precio_sugerido": 0})
    rd = client.post("/demandas", headers=hp, json={"origen_localidad": "A2", "origen_lat": 40.1, "origen_lon": -3.0, "destino_localidad": "B2", "destino_lat": 40.9, "destino_lon": -3.0, "kg": 100, "producto": "patatas", "urgente": 0})
    with get_connection() as conn:
        row = conn.execute("INSERT INTO matches (oferta_id, demanda_id, ahorro_estimado, co2_evitado_kg, score, estado, fecha_match) VALUES (?,?,?,?,?,'entregado',datetime('now')) RETURNING id", (ro.json()["id"], rd.json()["id"], 1.0, 0.1, 50.0)).fetchone()
        mid = int(dict(row)["id"])
    r = client.post(f"/matches/{mid}/status", headers=ht, json={"estado": "pendiente"})
    assert r.status_code == 409
    assert "invalid_status_transition" in str(r.json())


def test_procedencia_tipo_observado_requires_admin(monkeypatch):
    _buckets.clear()
    monkeypatch.setattr("src.api.routes.ofertas.enqueue_match_run", lambda **kw: {"id": 0})
    ht = _reg("neg-obs@example.com", "transportista")
    r = client.post("/ofertas", headers=ht, json={"origen_localidad": "A", "origen_lat": 40.0, "origen_lon": -3.0, "destino_localidad": "B", "destino_lat": 41.0, "destino_lon": -3.0, "fecha": "2026-12-23", "capacidad_disponible_kg": 1000, "precio_sugerido": 0, "procedencia_tipo": "observado"})
    assert r.status_code == 403