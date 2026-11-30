import sys

sys.path.insert(0, ".")

from fastapi.testclient import TestClient

from src.api.main import app

client = TestClient(app)


def test_http_error_shape_keeps_detail_and_adds_error():
    r = client.get("/ofertas/99999999")
    assert r.status_code == 404
    body = r.json()
    assert body["detail"] == "Oferta no encontrada"
    assert body["error"]["code"]
    assert body["error"]["message"]
    assert "correlation_id" in body["error"]


def test_validation_error_shape():
    # missing required fields
    r = client.post("/auth/register", json={"email": "bad"})
    assert r.status_code == 422
    body = r.json()
    assert "detail" in body
    assert body["error"]["code"] == "validation_error"