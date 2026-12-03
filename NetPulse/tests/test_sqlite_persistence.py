from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.db import database
from app.main import app
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService


@pytest.fixture
def database_engine(tmp_path, monkeypatch):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'test.db'}",
        connect_args={"check_same_thread": False},
    )
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(database, "SessionLocal", sessionmaker(bind=engine))
    yield engine
    engine.dispose()


@pytest.fixture
def client(database_engine):
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def router_device():
    return {
        "device_id": "RTR-101",
        "name": "Branch Router",
        "device_type": "router",
        "ip_address": "192.168.10.1",
        "status": "online",
    }


def test_api_workflow_and_persistence(client, database_engine, router_device):
    switch = {
        "device_id": "SW-102",
        "name": "Floor Switch",
        "device_type": "switch",
        "ip_address": "192.168.10.2",
        "status": "online",
    }
    assert client.get("/health").json() == {"status": "ok"}
    assert client.post("/devices", json=router_device).status_code == 201
    assert client.post("/devices", json=switch).status_code == 201
    assert client.post("/devices", json=router_device).status_code == 409
    assert client.post("/devices", json={**router_device, "ip_address": "bad"}).status_code == 422
    assert client.get("/devices/missing").status_code == 404
    assert client.patch("/devices/missing/status", json={"status": "offline"}).status_code == 404
    assert client.get("/devices/missing/probe").status_code == 404
    assert client.get("/devices/summary").json() == {
        "total_devices": 2,
        "online_count": 2,
        "offline_count": 0,
        "device_types": ["router", "switch"],
    }
    assert client.get("/devices/RTR-101").json() == router_device
    for _ in range(2):
        response = client.patch("/devices/RTR-101/status", json={"status": "offline"})
        assert response.status_code == 200
        assert response.json()["status"] == "offline"
    alerts = client.get("/alerts").json()
    assert len(alerts) == 1
    assert alerts[0]["device_id"] == "RTR-101"
    assert alerts[0]["timestamp"].endswith("Z")
    assert client.get("/devices/RTR-101/probe").json() == {
        "device_id": "RTR-101", "reachable": True, "simulated": True
    }
    assert client.get("/alerts").json() == alerts
    assert client.get("/devices/summary").json() == {
        "total_devices": 2,
        "online_count": 1,
        "offline_count": 1,
        "device_types": ["router", "switch"],
    }
    with sessionmaker(bind=database_engine)() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        assert service.get("RTR-101").status == "offline"
        assert len(service.list_devices()) == 2
        assert len(service.list_alerts()) == 1
        assert service.list_alerts()[0].timestamp.utcoffset() == timedelta(0)
    with TestClient(app) as restarted_client:
        assert len(restarted_client.get("/devices").json()) == 2
        assert restarted_client.get("/alerts").json() == alerts


def test_rollback_status_and_alert(client, database_engine, router_device):
    assert client.post("/devices", json=router_device).status_code == 201
    unit_of_work = database.get_session()
    session = next(unit_of_work)
    service = DeviceService(SQLAlchemyDeviceRepository(session))
    service.update_status("RTR-101", "offline")
    session.flush()
    with pytest.raises(RuntimeError, match="forced failure"):
        unit_of_work.throw(RuntimeError("forced failure"))

    with sessionmaker(bind=database_engine)() as new_session:
        repository = SQLAlchemyDeviceRepository(new_session)
        assert repository.get_device("RTR-101").status == "online"
        assert repository.list_alerts() == []


def test_initial_offline_device_has_no_alert(client, router_device):
    assert client.post("/devices", json={**router_device, "status": "offline"}).status_code == 201
    assert client.get("/alerts").json() == []


def test_commit_failure_is_reported_before_response(
    client, database_engine, monkeypatch, router_device
):
    class FailingSession(Session):
        def commit(self):
            raise RuntimeError("forced commit failure")

    monkeypatch.setattr(
        database, "SessionLocal", sessionmaker(bind=database_engine, class_=FailingSession)
    )
    with TestClient(app, raise_server_exceptions=False) as failing_client:
        response = failing_client.post("/devices", json=router_device)
    assert response.status_code == 500
    with Session(database_engine) as session:
        assert SQLAlchemyDeviceRepository(session).list_devices() == []