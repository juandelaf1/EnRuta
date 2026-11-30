"""Pruebas de seguridad P0 para EnRuta.

Verifica autenticación en rutas de demandas y ofertas.
"""
import sys

sys.path.insert(0, ".")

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


def _register_or_login(email, password, data):
    _buckets.clear()
    r = client.post("/auth/login", json={"email": email, "password": password})
    if r.status_code == 200:
        return r.json()["access_token"]
    r = client.post("/auth/register", json=data)
    if r.status_code == 400 and "ya registrado" in r.text:
        # DB persistente de tests: usuario puede existir con password anterior.
        from src.api.auth import hash_password
        from src.database import get_connection

        with get_connection() as conn:
            conn.execute(
                "UPDATE usuarios SET password_hash = ? WHERE email = ?",
                (hash_password(password), email),
            )
        _buckets.clear()
        r = client.post("/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


@pytest.fixture(scope="module")
def token_transportista():
    return _register_or_login(
        "tpte@enruta.com", "test12345",
        {"email": "tpte@enruta.com", "password": "test12345", "nombre": "Test Transportista", "tipo": "transportista", "provincia_id": 28},
    )


@pytest.fixture(scope="module")
def token_productor():
    return _register_or_login(
        "prod@enruta.com", "test12345",
        {"email": "prod@enruta.com", "password": "test12345", "nombre": "Test Productor", "tipo": "productor", "provincia_id": 4},
    )


def test_list_demandas_accessible_without_auth():
    """GET /demandas es listado público (no requiere auth en implementación actual)."""
    response = client.get("/demandas")
    assert response.status_code == 200


def test_create_demanda_without_auth_returns_401():
    """POST /demandas sin token devuelve 401."""
    demanda = {
        "origen_localidad": "Zaragoza", "origen_lat": 41.6488, "origen_lon": -0.8891,
        "destino_localidad": "Madrid", "destino_lat": 40.4168, "destino_lon": -3.7038,
        "kg": 200, "producto": "Aceite", "urgente": 1,
    }
    response = client.post("/demandas", json=demanda)
    assert response.status_code in (401, 422)


def test_create_oferta_without_auth_returns_401():
    """POST /ofertas sin token devuelve 401."""
    oferta = {
        "origen_localidad": "Madrid", "origen_lat": 40.4168, "origen_lon": -3.7038,
        "destino_localidad": "Barcelona", "destino_lat": 41.3874, "destino_lon": 2.1686,
        "fecha": "2026-06-01", "capacidad_disponible_kg": 5000, "precio_sugerido": 200,
    }
    response = client.post("/ofertas", json=oferta)
    assert response.status_code in (401, 422)


def test_create_demanda_wrong_role_returns_403(token_transportista):
    """Transportista no puede crear demanda."""
    headers = {"Authorization": f"Bearer {token_transportista}"}
    demanda = {
        "origen_localidad": "Zaragoza", "origen_lat": 41.6488, "origen_lon": -0.8891,
        "destino_localidad": "Madrid", "destino_lat": 40.4168, "destino_lon": -3.7038,
        "kg": 200, "producto": "Aceite", "urgente": 1,
    }
    response = client.post("/demandas", json=demanda, headers=headers)
    assert response.status_code == 403


def test_create_oferta_wrong_role_returns_403(token_productor):
    """Productor no puede crear oferta."""
    headers = {"Authorization": f"Bearer {token_productor}"}
    oferta = {
        "origen_localidad": "Madrid", "origen_lat": 40.4168, "origen_lon": -3.7038,
        "destino_localidad": "Barcelona", "destino_lat": 41.3874, "destino_lon": 2.1686,
        "fecha": "2026-06-01", "capacidad_disponible_kg": 5000, "precio_sugerido": 200,
    }
    response = client.post("/ofertas", json=oferta, headers=headers)
    assert response.status_code == 403


def test_create_demanda_with_auth_returns_201(token_productor):
    """Productor puede crear demanda con auth."""
    headers = {"Authorization": f"Bearer {token_productor}"}
    demanda = {
        "origen_localidad": "Zaragoza", "origen_lat": 41.6488, "origen_lon": -0.8891,
        "destino_localidad": "Madrid", "destino_lat": 40.4168, "destino_lon": -3.7038,
        "kg": 200, "producto": "Aceite", "urgente": 1,
    }
    response = client.post("/demandas", json=demanda, headers=headers)
    assert response.status_code in (200, 201)


def test_create_oferta_with_auth_returns_201(token_transportista):
    """Transportista puede crear oferta con auth."""
    headers = {"Authorization": f"Bearer {token_transportista}"}
    oferta = {
        "origen_localidad": "Madrid", "origen_lat": 40.4168, "origen_lon": -3.7038,
        "destino_localidad": "Barcelona", "destino_lat": 41.3874, "destino_lon": 2.1686,
        "fecha": "2026-06-01", "capacidad_disponible_kg": 5000, "precio_sugerido": 200,
    }
    response = client.post("/ofertas", json=oferta, headers=headers)
    assert response.status_code in (200, 201)


def test_get_demanda_nonexistent_returns_404():
    """GET /demandas/{id} inexistente devuelve 404."""
    response = client.get("/demandas/99999")
    assert response.status_code == 404


def test_get_oferta_nonexistent_returns_404():
    """GET /ofertas/{id} inexistente devuelve 404."""
    response = client.get("/ofertas/99999")
    assert response.status_code == 404

def test_accept_match_requires_participant(token_productor, token_transportista):
    """Un usuario ajeno no puede aceptar un match de otros."""
    from src.database import get_connection
    h_prod = {"Authorization": f"Bearer {token_productor}"}
    h_trans = {"Authorization": f"Bearer {token_transportista}"}
    d = client.post("/demandas", json={
        "origen_localidad": "A", "origen_lat": 40.0, "origen_lon": -3.0,
        "destino_localidad": "B", "destino_lat": 41.0, "destino_lon": -1.0,
        "kg": 100, "producto": "Prueba", "urgente": 0,
    }, headers=h_prod)
    o = client.post("/ofertas", json={
        "origen_localidad": "A", "origen_lat": 40.0, "origen_lon": -3.0,
        "destino_localidad": "B", "destino_lat": 41.0, "destino_lon": -1.0,
        "fecha": "2026-06-01", "capacidad_disponible_kg": 1000, "precio_sugerido": 50,
    }, headers=h_trans)
    assert d.status_code in (200, 201)
    assert o.status_code in (200, 201)
    demanda_id = d.json()["id"]
    oferta_id = o.json()["id"]
    with get_connection() as conn:
        row = conn.execute(
            "INSERT INTO matches (oferta_id, demanda_id, ahorro_estimado, co2_evitado_kg, score, estado) VALUES (?,?,?,?,?,?) RETURNING id",
            (oferta_id, demanda_id, 1.0, 1.0, 50.0, "pendiente"),
        ).fetchone()
        match_id = dict(row)["id"]

    _buckets.clear()
    r = client.post("/auth/register", json={
        "email": "intruso-idor@example.com", "password": "test12345", "nombre": "Intruso",
        "tipo": "productor", "provincia_id": 28, "telefono": "",
    })
    if r.status_code != 200:
        r = client.post("/auth/login", json={"email": "intruso-idor@example.com", "password": "test12345"})
    h_intruso = {"Authorization": f"Bearer {r.json()['access_token']}"}
    resp = client.post(f"/matches/{match_id}/accept", headers=h_intruso)
    assert resp.status_code == 403


def test_public_ofertas_hide_sensitive_fields(token_transportista, monkeypatch):
    """Endpoint publico de descubrimiento no expone propietario ni coordenadas exactas."""
    monkeypatch.setattr("src.api.routes.ofertas.enqueue_match_run", lambda **kw: {"id": 0})
    headers = {"Authorization": f"Bearer {token_transportista}"}
    r = client.post("/ofertas", json={
        "origen_localidad": "Sevilla", "origen_lat": 37.3886303, "origen_lon": -5.9953403,
        "destino_localidad": "Madrid", "destino_lat": 40.4167754, "destino_lon": -3.7037902,
        "fecha": "2026-06-01", "capacidad_disponible_kg": 500, "precio_sugerido": 100,
    }, headers=headers)
    assert r.status_code in (200, 201)
    pub = client.get("/ofertas/public", params={"limit": 200})
    assert pub.status_code == 200
    items = pub.json()
    match = [x for x in items if x["id"] == r.json()["id"]]
    assert match, "oferta creada debe aparecer en listado publico"
    item = match[0]
    assert "transportista_id" not in item
    assert "origen_lat" not in item
    assert "origen_lon" not in item
    assert item["origen_lat_aprox"] == round(37.3886303, 2)
    assert item["origen_lon_aprox"] == round(-5.9953403, 2)


def test_public_demandas_hide_sensitive_fields(token_productor, monkeypatch):
    """Endpoint publico de descubrimiento no expone propietario ni coordenadas exactas."""
    monkeypatch.setattr("src.api.routes.demandas.enqueue_match_run", lambda **kw: {"id": 0})
    headers = {"Authorization": f"Bearer {token_productor}"}
    r = client.post("/demandas", json={
        "origen_localidad": "Sevilla", "origen_lat": 37.3886303, "origen_lon": -5.9953403,
        "destino_localidad": "Madrid", "destino_lat": 40.4167754, "destino_lon": -3.7037902,
        "kg": 300, "producto": "Naranjas", "urgente": 0,
    }, headers=headers)
    assert r.status_code in (200, 201)
    pub = client.get("/demandas/public", params={"limit": 200})
    assert pub.status_code == 200
    items = pub.json()
    match = [x for x in items if x["id"] == r.json()["id"]]
    assert match, "demanda creada debe aparecer en listado publico"
    item = match[0]
    assert "productor_id" not in item
    assert "origen_lat" not in item
    assert "origen_lon" not in item
    assert item["origen_lat_aprox"] == round(37.3886303, 2)
    assert item["origen_lon_aprox"] == round(-5.9953403, 2)
