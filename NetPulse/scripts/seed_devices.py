"""Insert the demo device dataset idempotently. Run from the project root:

python -m scripts.seed_devices
"""

import sys
from pathlib import Path

# Lets `python scripts/seed_devices.py` import the `app` package.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.db import database  # noqa: E402
from app.models import DeviceCreate  # noqa: E402
from app.repositories.sqlalchemy_device_repository import (  # noqa: E402
    SQLAlchemyDeviceRepository,
)
from app.services.device_service import DeviceService  # noqa: E402

# The dataset has no ID column; the device name is used as the stable device_id.
_ROWS = [
    ("Cisco-Core-Router-01", "router", "192.168.60.11", "online"),
    ("Branch-Router-02", "router", "192.168.60.12", "offline"),
    ("Office-Router-03", "router", "192.168.60.13", "online"),
    ("Edge-Router-04", "router", "192.168.60.14", "online"),
    ("Lab-Router-05", "router", "192.168.60.15", "offline"),
    ("Cisco-Edge-Switch-01", "switch", "10.20.60.21", "online"),
    ("Floor-Switch-02", "switch", "10.20.60.22", "online"),
    ("Branch-Switch-03", "switch", "10.20.60.23", "offline"),
    ("Lab-Switch-04", "switch", "10.20.60.24", "online"),
    ("Access-Switch-05", "switch", "10.20.60.25", "online"),
    ("App-Server-01", "server", "172.16.60.31", "online"),
    ("Database-Server-02", "server", "172.16.60.32", "online"),
    ("Backup-Server-03", "server", "172.16.60.33", "offline"),
    ("File-Server-04", "server", "172.16.60.34", "online"),
    ("Monitoring-Server-05", "server", "172.16.60.35", "online"),
]

DEMO_DEVICES = [
    DeviceCreate(
        device_id=name,
        name=name,
        device_type=device_type,
        ip_address=ip_address,
        status=status,
    )
    for name, device_type, ip_address, status in _ROWS
]


def seed_devices() -> tuple[int, int]:
    database.create_tables()
    inserted = 0
    skipped = 0
    with database.SessionLocal() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        existing_ids = {device.device_id for device in service.list_devices()}
        for device in DEMO_DEVICES:
            if device.device_id in existing_ids:
                skipped += 1
                continue
            service.register(device)
            inserted += 1
        session.commit()
    return inserted, skipped


def main() -> None:
    inserted, skipped = seed_devices()
    print(f"inserted={inserted} skipped={skipped}")


if __name__ == "__main__":
    main()
