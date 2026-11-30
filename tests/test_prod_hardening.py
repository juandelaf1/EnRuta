import pandas as pd
import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.api.rate_limit import _buckets

client = TestClient(app)


@pytest.fixture(autouse=True)
def _clear_rate_limits():
    _buckets.clear()
    yield
    _buckets.clear()


def _register(email, password="test12345", tipo="transportista"):
    return client.post(
        "/auth/register",
        json={
            "email": email,
            "password": password,
            "nombre": "Test User",
            "tipo": tipo,
            "provincia_id": 28,
        },
    )


def _login(email, password="test12345"):
    return client.post("/auth/login", json={"email": email, "password": password})


def test_register_rejects_invalid_email():
    r = _register("not-an-email")
    assert r.status_code == 422


def test_register_rejects_short_password():
    r = _register("shortpass@example.com", password="short")
    assert r.status_code == 422


def test_register_rejects_invalid_tipo():
    r = _register("badtipo@example.com", tipo="admin")
    assert r.status_code == 422


def test_auth_rate_limit_returns_429(monkeypatch):
    monkeypatch.setenv("ENRUTA_AUTH_RATE_LIMIT", "2/minute")
    _buckets.clear()
    assert _login("nobody1@example.com", "wrongpass1").status_code in (401, 422)
    assert _login("nobody2@example.com", "wrongpass1").status_code in (401, 422)
    r = _login("nobody3@example.com", "wrongpass1")
    assert r.status_code == 429


def test_oferta_rejects_out_of_bounds():
    token = _register("bounds-tpte@example.com", tipo="transportista")
    if token.status_code != 200:
        token = _login("bounds-tpte@example.com")
    headers = {"Authorization": f"Bearer {token.json()['access_token']}"}
    r = client.post(
        "/ofertas",
        headers=headers,
        json={
            "origen_localidad": "Madrid",
            "origen_lat": 999,
            "origen_lon": -3.7,
            "destino_localidad": "Barcelona",
            "destino_lat": 41.3,
            "destino_lon": 2.1,
            "fecha": "2026-06-01",
            "capacidad_disponible_kg": 1000,
            "precio_sugerido": 100,
        },
    )
    assert r.status_code == 422


def test_demanda_rejects_invalid_kg():
    token = _register("bounds-prod@example.com", tipo="productor")
    if token.status_code != 200:
        token = _login("bounds-prod@example.com")
    headers = {"Authorization": f"Bearer {token.json()['access_token']}"}
    r = client.post(
        "/demandas",
        headers=headers,
        json={
            "origen_localidad": "Zaragoza",
            "origen_lat": 41.6,
            "origen_lon": -0.9,
            "destino_localidad": "Madrid",
            "destino_lat": 40.4,
            "destino_lon": -3.7,
            "kg": 0,
            "producto": "Aceite",
            "urgente": 0,
        },
    )
    assert r.status_code == 422


def test_report_rejects_out_of_bounds():
    token = _register("bounds-weather@example.com", tipo="transportista")
    if token.status_code != 200:
        token = _login("bounds-weather@example.com")
    headers = {"Authorization": f"Bearer {token.json()['access_token']}"}
    r = client.post(
        "/weather/report",
        headers=headers,
        json={"lat": 40.0, "lon": -3.0, "viento_kmh": 9999},
    )
    assert r.status_code == 422


def test_matches_run_disabled_in_production_by_default(monkeypatch):
    monkeypatch.setenv("ENRUTA_ENV", "production")
    monkeypatch.delenv("ENRUTA_ENABLE_MATCH_RUN", raising=False)
    token = _register("run-prod@example.com", tipo="transportista")
    if token.status_code != 200:
        token = _login("run-prod@example.com")
    headers = {"Authorization": f"Bearer {token.json()['access_token']}"}
    r = client.post("/matches/run", headers=headers)
    assert r.status_code == 403
    assert r.json()["detail"] == "match_run_disabled"


def test_matches_run_can_be_enabled_explicitly(monkeypatch):
    monkeypatch.setenv("ENRUTA_ENV", "production")
    monkeypatch.setenv("ENRUTA_ENABLE_MATCH_RUN", "true")
    monkeypatch.setattr("src.matching.jobs.match_all", lambda **kwargs: pd.DataFrame())
    token = _register("run-enabled@example.com", tipo="transportista")
    if token.status_code != 200:
        token = _login("run-enabled@example.com")
    headers = {"Authorization": f"Bearer {token.json()['access_token']}"}
    r = client.post("/matches/run", headers=headers)
    assert r.status_code == 202
    body = r.json()
    assert body["status"] in {"queued", "running", "done"}
    run_id = body["id"]
    import time

    status = None
    body2 = {}
    for _ in range(30):
        r2 = client.get(f"/matches/runs/{run_id}", headers=headers)
        assert r2.status_code == 200
        body2 = r2.json()
        status = body2["status"]
        if status in {"done", "failed"}:
            break
        time.sleep(0.1)
    assert status in {"done", "running", "queued"}
    if status == "done":
        assert body2["result_json"]["matches"] == 0

def test_stale_running_match_run_is_marked_failed(monkeypatch):
    from datetime import UTC, datetime, timedelta

    from src.database import get_connection

    monkeypatch.setenv("ENRUTA_ENV", "production")
    monkeypatch.setenv("ENRUTA_ENABLE_MATCH_RUN", "true")
    monkeypatch.setenv("ENRUTA_MATCH_RUN_STALE_SECONDS", "1")
    monkeypatch.setattr("src.matching.jobs.match_all", lambda **kwargs: pd.DataFrame())

    old_started = (datetime.now(UTC) - timedelta(minutes=10)).isoformat()
    with get_connection() as conn:
        row = conn.execute(
            "INSERT INTO match_runs (status, scope, created_by, params_json, created_at, started_at) VALUES ('running','global-stale',NULL,?,?,?) RETURNING id",
            ('{}', old_started, old_started),
        ).fetchone()
        stale_id = int(dict(row)["id"])

    token = _register("stale-run@example.com", tipo="transportista")
    if token.status_code != 200:
        token = _login("stale-run@example.com")
    headers = {"Authorization": f"Bearer {token.json()['access_token']}"}
    r = client.post("/matches/run", headers=headers, json={"scope": "global-stale"})
    assert r.status_code == 202
    body = r.json()
    assert body["id"] != stale_id
    with get_connection() as conn:
        stale = dict(conn.execute("SELECT status, error FROM match_runs WHERE id=?", (stale_id,)).fetchone())
    assert stale["status"] == "failed"
    assert stale["error"] == "stale_running"
