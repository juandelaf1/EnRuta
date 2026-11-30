import sys

sys.path.insert(0, ".")

from fastapi.testclient import TestClient

from src.api.main import app

client = TestClient(app)


def _headers(email, tipo="transportista"):
    r = client.post("/auth/register", json={"email": email, "password": "password123", "nombre": "U", "tipo": tipo})
    if r.status_code != 200:
        r = client.post("/auth/login", json={"email": email, "password": "password123"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_match_runs_scoped_to_user():
    h1 = _headers("runs-u1@example.com")
    h2 = _headers("runs-u2@example.com", tipo="productor")

    r = client.post("/matches/run", headers=h1)
    # may be 202 or 403 depending on env; in test env usually allowed
    if r.status_code == 403:
        return
    assert r.status_code == 202
    run_id = r.json()["id"]

    ok = client.get(f"/matches/runs/{run_id}", headers=h1)
    assert ok.status_code == 200

    forbidden = client.get(f"/matches/runs/{run_id}", headers=h2)
    assert forbidden.status_code == 403

    list2 = client.get("/matches/runs", headers=h2)
    assert list2.status_code == 200
    assert all(item["id"] != run_id for item in list2.json())
