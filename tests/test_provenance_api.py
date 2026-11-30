import sys

sys.path.insert(0, ".")

from fastapi.testclient import TestClient

from src.api.main import app
from src.api.rate_limit import _buckets
from src.database import get_connection

client = TestClient(app)


def _reg(email, tipo="productor"):
    r = client.post("/auth/register", json={"email": email, "password": "password123", "nombre": "U", "tipo": tipo})
    if r.status_code != 200:
        r = client.post("/auth/login", json={"email": email, "password": "password123"})
    b = r.json()
    return {"Authorization": f"Bearer {b['access_token']}"}, b["user"]["id"]


def test_provenance_admin_endpoints():
    _buckets.clear()
    h, uid = _reg("prov-admin@example.com", "productor")
    with get_connection() as conn:
        conn.execute("UPDATE usuarios SET tipo='admin' WHERE id=?", (uid,))
    # refresh token not needed; tipo is read from DB in get_current_user

    key = "mapa_test_unique_001"
    r = client.post("/provenance/sources", headers=h, json={"source_key": key, "name": "MAPA Test", "kind": "official", "url": "https://example.com"})
    assert r.status_code in (200, 409)
    if r.status_code == 200:
        assert r.json()["source_key"] == key

    r2 = client.get("/provenance/sources", headers=h)
    assert r2.status_code == 200
    assert any(s["source_key"] == key for s in r2.json())

    r3 = client.get("/provenance/entity/oferta/1", headers=h)
    assert r3.status_code == 200
    assert isinstance(r3.json(), list)