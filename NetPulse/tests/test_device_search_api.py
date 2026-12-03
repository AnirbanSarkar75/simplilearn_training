import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db import database
from app.main import app

DEVICES = [
    {"device_id": "Core-Router-01", "name": "Core Router", "device_type": "router", "ip_address": "10.1.0.1", "status": "online"},
    {"device_id": "Edge-Router-02", "name": "Edge Router", "device_type": "router", "ip_address": "10.1.0.2", "status": "offline"},
    {"device_id": "Access-Switch-03", "name": "Access Switch", "device_type": "switch", "ip_address": "10.2.0.3", "status": "offline"},
    {"device_id": "File-Server-04", "name": "Files", "device_type": "server", "ip_address": "172.16.0.4", "status": "online"},
]


@pytest.fixture
def client(tmp_path, monkeypatch):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'search.db'}",
        connect_args={"check_same_thread": False},
    )
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(database, "SessionLocal", sessionmaker(bind=engine))
    with TestClient(app) as test_client:
        for device in DEVICES:
            assert test_client.post("/devices", json=device).status_code == 201
        yield test_client
    engine.dispose()


def ids(response):
    assert response.status_code == 200
    return [device["device_id"] for device in response.json()]


def test_search_matches_id_name_and_ip_case_insensitively(client):
    assert ids(client.get("/devices", params={"search": "edge"})) == ["Edge-Router-02"]
    assert ids(client.get("/devices", params={"search": "ACCESS SWITCH"})) == ["Access-Switch-03"]
    assert ids(client.get("/devices", params={"search": "172.16"})) == ["File-Server-04"]


def test_status_and_device_type_filters(client):
    assert ids(client.get("/devices", params={"status": "offline"})) == ["Access-Switch-03", "Edge-Router-02"]
    assert ids(client.get("/devices", params={"device_type": "router"})) == ["Core-Router-01", "Edge-Router-02"]
    assert ids(client.get("/devices", params={"device_type": "server"})) == ["File-Server-04"]


def test_combined_search_and_filters_in_one_request(client):
    response = client.get(
        "/devices",
        params={"search": "router", "status": "offline", "device_type": "router"},
    )
    assert ids(response) == ["Edge-Router-02"]


def test_no_match_returns_empty_list(client):
    response = client.get("/devices", params={"search": "no-such-device"})
    assert response.status_code == 200
    assert response.json() == []


def test_invalid_filter_values_return_422(client):
    assert client.get("/devices", params={"status": "unknown"}).status_code == 422
    assert client.get("/devices", params={"device_type": "firewall"}).status_code == 422


def test_limit_and_offset_work_with_filters(client):
    response = client.get("/devices", params={"status": "offline", "limit": 1, "offset": 1})
    assert ids(response) == ["Edge-Router-02"]
