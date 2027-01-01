from fastapi.testclient import TestClient

from src.main import app

client = TestClient(app)


def test_root():
    r = client.get("/")
    assert r.status_code == 200
    assert r.json()["app"] == "cloud-lab"


def test_health_memory():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_notes_roundtrip():
    r = client.post("/notes", json={"text": "primeira nota"})
    assert r.status_code == 201
    notes = client.get("/notes").json()
    assert any(n["text"] == "primeira nota" for n in notes)


def test_error_always_fails_with_rate_1():
    r = client.get("/error?rate=1")
    assert r.status_code == 500


def test_error_never_fails_with_rate_0():
    r = client.get("/error?rate=0")
    assert r.status_code == 200


def test_metrics_exposed():
    client.get("/")
    r = client.get("/metrics")
    assert r.status_code == 200
    assert "http_requests_total" in r.text
