import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db import database
from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'test.db'}",
        connect_args={"check_same_thread": False},
    )
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(database, "SessionLocal", sessionmaker(bind=engine))
    with TestClient(app) as test_client:
        yield test_client
    engine.dispose()


@pytest.fixture
def device():
    return {
        "device_id": "RTR-200",
        "name": "Lab Router",
        "device_type": "router",
        "ip_address": "10.0.0.1",
        "status": "online",
    }


def test_registration_persists_and_is_listed(client, device):
    response = client.post("/devices", json=device)
    assert response.status_code == 201
    assert response.json() == device
    assert client.get("/devices/RTR-200").json() == device
    assert client.get("/devices", params={"search": "RTR-200"}).json() == [device]


def test_status_defaults_to_online(client, device):
    del device["status"]
    response = client.post("/devices", json=device)
    assert response.status_code == 201
    assert response.json()["status"] == "online"


@pytest.mark.parametrize(
    "field, value",
    [
        ("device_id", "   "),
        ("name", ""),
        ("name", "  "),
        ("device_type", "firewall"),
        ("ip_address", "not-an-ip"),
        ("ip_address", "2001:db8::1"),
        ("status", "unknown"),
    ],
)
def test_invalid_fields_are_rejected(client, device, field, value):
    response = client.post("/devices", json={**device, field: value})
    assert response.status_code == 422
    assert client.get("/devices").json() == []


def test_duplicate_returns_409_with_message(client, device):
    assert client.post("/devices", json=device).status_code == 201
    response = client.post("/devices", json=device)
    assert response.status_code == 409
    assert response.json() == {"detail": "Device 'RTR-200' already exists."}
    assert len(client.get("/devices").json()) == 1


def test_response_carries_request_id(client, device):
    response = client.post("/devices", json=device, headers={"X-Request-ID": "reg-123"})
    assert response.headers["X-Request-ID"] == "reg-123"
    duplicate = client.post("/devices", json=device)
    assert duplicate.headers["X-Request-ID"]


def test_cors_allows_vite_dev_origin(client, device):
    response = client.options(
        "/devices",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"

    post = client.post("/devices", json=device, headers={"Origin": "http://localhost:5173"})
    assert post.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_cors_rejects_unknown_origin(client):
    response = client.options(
        "/devices",
        headers={
            "Origin": "http://evil.example",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert "access-control-allow-origin" not in response.headers
