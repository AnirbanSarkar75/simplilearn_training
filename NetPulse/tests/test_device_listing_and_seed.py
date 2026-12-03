import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db import database
from app.main import app
from app.models import DeviceCreate
from app.repositories.device_repository import InMemoryDeviceRepository
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DEFAULT_PAGE_SIZE, DeviceService
from scripts.seed_devices import DEMO_DEVICES, seed_devices


def make(device_id, device_type="router", status="online", ip="192.168.1.1"):
    return DeviceCreate(
        device_id=device_id,
        name=device_id,
        device_type=device_type,
        ip_address=ip,
        status=status,
    )


@pytest.fixture
def service():
    svc = DeviceService(InMemoryDeviceRepository())
    svc.register(make("SW-2", "switch", "offline", "10.0.0.2"))
    svc.register(make("RTR-1"))
    svc.register(make("SRV-3", "server", "online", "172.16.0.3"))
    return svc


def ids(devices):
    return [device.device_id for device in devices]


def test_no_params_returns_all_sorted_by_device_id(service):
    assert ids(service.list_devices()) == ["RTR-1", "SRV-3", "SW-2"]


def test_filters_by_status_type_and_search(service):
    assert ids(service.list_devices(status="offline")) == ["SW-2"]
    assert ids(service.list_devices(device_type="server")) == ["SRV-3"]
    assert ids(service.list_devices(search="172.16")) == ["SRV-3"]
    assert ids(service.list_devices(search="rtr")) == ["RTR-1"]


def test_limit_and_offset_apply_after_sorting(service):
    assert ids(service.list_devices(limit=2)) == ["RTR-1", "SRV-3"]
    assert ids(service.list_devices(offset=1)) == ["SRV-3", "SW-2"]
    assert ids(service.list_devices(offset=1, limit=1)) == ["SRV-3"]


def test_offset_without_limit_uses_default_page_size():
    svc = DeviceService(InMemoryDeviceRepository())
    for index in range(DEFAULT_PAGE_SIZE + 5):
        svc.register(make(f"DEV-{index:02d}"))

    assert len(svc.list_devices(offset=0)) == DEFAULT_PAGE_SIZE
    assert len(svc.list_devices(offset=DEFAULT_PAGE_SIZE)) == 5


@pytest.fixture
def client(tmp_path, monkeypatch):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'listing.db'}",
        connect_args={"check_same_thread": False},
    )
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(database, "SessionLocal", sessionmaker(bind=engine))
    with TestClient(app) as test_client:
        yield test_client
    engine.dispose()


@pytest.mark.parametrize(
    "query",
    ["limit=0", "limit=101", "offset=-1"],
)
def test_invalid_pagination_returns_422(client, query):
    assert client.get(f"/devices?{query}").status_code == 422


@pytest.fixture
def seed_db(tmp_path, monkeypatch):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'seed.db'}",
        connect_args={"check_same_thread": False},
    )
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(database, "SessionLocal", sessionmaker(bind=engine))
    database.create_tables()
    yield engine
    engine.dispose()


def test_seed_inserts_15_then_skips_and_keeps_unrelated_devices(seed_db):
    with database.SessionLocal() as session:
        DeviceService(SQLAlchemyDeviceRepository(session)).register(
            make("UNRELATED-1", ip="10.9.9.9")
        )
        session.commit()

    assert len(DEMO_DEVICES) == 15
    assert seed_devices() == (15, 0)
    assert seed_devices() == (0, 15)

    with database.SessionLocal() as session:
        devices = SQLAlchemyDeviceRepository(session).list_devices()
    assert len(devices) == 16
    assert "UNRELATED-1" in {device.device_id for device in devices}
