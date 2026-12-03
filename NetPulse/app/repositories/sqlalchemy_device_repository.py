from datetime import timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow
from app.models import AlertResponse, DeviceCreate, DeviceResponse, DeviceStatus


class SQLAlchemyDeviceRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    @staticmethod
    def _device(row: DeviceRow) -> DeviceResponse:
        return DeviceResponse.model_validate(row, from_attributes=True)

    @staticmethod
    def _alert(row: AlertRow) -> AlertResponse:
        timestamp = row.timestamp
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        return AlertResponse(
            device_id=row.device_id, message=row.message, timestamp=timestamp
        )

    def add_device(self, device: DeviceCreate) -> DeviceResponse:
        row = DeviceRow(**device.model_dump())
        self._session.add(row)
        return self._device(row)

    def list_devices(self) -> list[DeviceResponse]:
        rows = self._session.scalars(select(DeviceRow)).all()
        return [self._device(row) for row in rows]

    def get_device(self, device_id: str) -> DeviceResponse | None:
        row = self._session.scalar(
            select(DeviceRow).where(DeviceRow.device_id == device_id)
        )
        return self._device(row) if row is not None else None

    def update_status(
        self, device_id: str, new_status: DeviceStatus
    ) -> DeviceResponse | None:
        row = self._session.scalar(
            select(DeviceRow).where(DeviceRow.device_id == device_id)
        )
        if row is None:
            return None
        row.status = new_status
        return self._device(row)

    def save_alert(self, alert: AlertResponse) -> AlertResponse:
        self._session.add(AlertRow(**alert.model_dump()))
        return alert.model_copy(deep=True)

    def list_alerts(self) -> list[AlertResponse]:
        rows = self._session.scalars(select(AlertRow).order_by(AlertRow.id)).all()
        return [self._alert(row) for row in rows]