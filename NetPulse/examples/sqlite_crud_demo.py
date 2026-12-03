from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.database import Base
from app.db.models import DeviceRow


def main() -> None:
    with TemporaryDirectory() as directory:
        database_path = Path(directory) / "crud_demo.db"
        engine = create_engine(f"sqlite:///{database_path}")
        try:
            Base.metadata.create_all(bind=engine)
            with Session(engine) as session:
                device = DeviceRow(
                    device_id="DEMO-1",
                    name="Demo Router",
                    device_type="router",
                    ip_address="192.168.10.1",
                    status="online",
                )
                session.add(device)
                session.commit()
                print(f"Create: registered {device.device_id}")

                device = session.scalar(
                    select(DeviceRow).where(DeviceRow.device_id == "DEMO-1")
                )
                assert device is not None
                print(f"Read: {device.name}, status {device.status}")

                device.status = "offline"
                session.commit()
                print(f"Update: status is now {device.status}")

                session.delete(device)
                session.commit()
                print(f"Delete: removed {device.device_id}")
        finally:
            engine.dispose()


if __name__ == "__main__":
    main()