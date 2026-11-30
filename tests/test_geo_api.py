import sys

sys.path.insert(0, ".")

from fastapi.testclient import TestClient

from src.api.main import app

client = TestClient(app)


def _auth_headers():
    r = client.post("/auth/register", json={"email": "geo@example.com", "password": "password123", "nombre": "Geo", "tipo": "productor"})
    if r.status_code != 200:
        r = client.post("/auth/login", json={"email": "geo@example.com", "password": "password123"})
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_geo_nearby_returns_procedencia():
    h = _auth_headers()
    r = client.get("/geo/nearby?lat=40.0&lon=-3.0&radio_km=50&tipo=ofertas", headers=h)
    assert r.status_code == 200
    body = r.json()
    assert body["tipo"] == "ofertas"
    assert "procedencia" in body
    assert "items" in body
    assert isinstance(body["items"], list)
